"""SSRF-hardened streaming downloader and image integrity inspector for KIE outputs."""

import asyncio
from dataclasses import dataclass
import ipaddress
import logging
from pathlib import Path
import socket
import struct
import tempfile
from typing import Any, Callable, Optional
from urllib.parse import urljoin, urlparse

import httpx

from app.core.config import Settings, get_settings
from app.core.exceptions import AppException
from app.services.asset_service import ALLOWED_IMAGE_TYPES, _detect_image_format

logger = logging.getLogger("shyft_studio.safe_downloader")

_BLOCKED_CONTENT_TYPES: frozenset[str] = frozenset(
    {
        "text/html",
        "application/xhtml+xml",
        "text/xml",
        "application/xml",
        "image/svg+xml",
        "application/javascript",
        "text/javascript",
        "application/x-msdownload",
        "application/x-executable",
    }
)

_DISALLOWED_HOST_SUFFIXES: tuple[str, ...] = (
    ".localhost",
    ".local",
    ".internal",
    ".localdomain",
)

_REDIRECT_STATUSES: frozenset[int] = frozenset({301, 302, 303, 307, 308})
_JPEG_SOF_MARKERS: frozenset[int] = frozenset(
    {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}
)


@dataclass(frozen=True)
class DownloadedImage:
    """Verified image bytes and parsed structural dimensions."""

    data: bytes
    content_type: str
    width: int
    height: int
    size_bytes: int


def safe_url_for_log(raw_url: str) -> str:
    """Strip query parameters and fragments before logging external URLs."""
    parsed = urlparse(raw_url)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _is_public_ip(ip_str: str) -> bool:
    """Return True only when ip_str and any embedded IPv4 addresses are publicly routable."""
    try:
        ip_obj = ipaddress.ip_address(ip_str.split("%", 1)[0])
    except ValueError:
        return False

    candidates: list[ipaddress.IPv4Address | ipaddress.IPv6Address] = [ip_obj]
    if isinstance(ip_obj, ipaddress.IPv6Address):
        for embedded in (ip_obj.ipv4_mapped, ip_obj.sixtofour):
            if embedded is not None:
                candidates.append(embedded)
        if ip_obj.teredo is not None:
            candidates.extend(ip_obj.teredo)

    for candidate in candidates:
        if (
            candidate.is_private
            or candidate.is_loopback
            or candidate.is_link_local
            or candidate.is_multicast
            or candidate.is_reserved
            or candidate.is_unspecified
            or not candidate.is_global
        ):
            return False
    return True


def _inspect_png_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 24 or data[12:16] != b"IHDR":
        raise ValueError("Malformed PNG IHDR header.")
    chunk_len = struct.unpack(">I", data[8:12])[0]
    if chunk_len != 13:
        raise ValueError("Invalid PNG IHDR chunk length.")
    width, height = struct.unpack(">II", data[16:24])
    return width, height


def _inspect_jpeg_dimensions(data: bytes) -> tuple[int, int]:
    size = len(data)
    if size < 12 or not data.startswith(b"\xff\xd8"):
        raise ValueError("Malformed JPEG header.")
    idx = 2
    while idx < size:
        while idx < size and data[idx] == 0xFF:
            idx += 1
        if idx >= size:
            break
        marker = data[idx]
        idx += 1
        if marker in {0x00, 0x01} or (0xD0 <= marker <= 0xD7):
            continue
        if marker in {0xD8, 0xD9, 0xDA}:
            break
        if idx + 2 > size:
            break
        seg_len = struct.unpack(">H", data[idx : idx + 2])[0]
        if seg_len < 2 or idx + seg_len > size:
            raise ValueError("Malformed JPEG segment length.")
        if marker in _JPEG_SOF_MARKERS:
            if seg_len < 7 or idx + 7 > size:
                raise ValueError("Truncated JPEG SOF frame.")
            height, width = struct.unpack(">HH", data[idx + 3 : idx + 7])
            return width, height
        idx += seg_len
    raise ValueError("JPEG image lacks structural frame dimensions.")


def _inspect_webp_dimensions(data: bytes) -> tuple[int, int]:
    if len(data) < 25 or data[:4] != b"RIFF" or data[8:12] != b"WEBP":
        raise ValueError("Malformed WEBP container.")
    fourcc = data[12:16]
    if fourcc == b"VP8 ":
        if len(data) < 30 or data[23:26] != b"\x9d\x01\x2a":
            raise ValueError("Invalid VP8 keyframe tag.")
        w_raw, h_raw = struct.unpack("<HH", data[26:30])
        return w_raw & 0x3FFF, h_raw & 0x3FFF
    if fourcc == b"VP8L":
        if data[20] != 0x2F:
            raise ValueError("Invalid VP8L signature.")
        bits = struct.unpack("<I", data[21:25])[0]
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if fourcc == b"VP8X":
        if len(data) < 30:
            raise ValueError("Truncated VP8X header.")
        width = int.from_bytes(data[24:27], "little") + 1
        height = int.from_bytes(data[27:30], "little") + 1
        return width, height
    raise ValueError("Unsupported or malformed WEBP chunk.")


def validate_image_bytes_and_dimensions(
    data: bytes,
    *,
    max_dimension: int = 8192,
    max_pixels: int = 35_000_000,
) -> tuple[str, int, int]:
    """Validate image magic bytes, reject script/HTML/binary payloads, and bound dimensions."""
    if not data:
        raise AppException(
            message="Downloaded image file is empty.",
            status_code=422,
            code="INVALID_IMAGE_CONTENT",
        )

    prefix = data[:256].lstrip().lower()
    if (
        prefix.startswith((b"<!doctype", b"<html", b"<svg", b"<?xml", b"<script", b"\x7felf", b"mz"))
        or b"<svg" in prefix
        or b"<script" in prefix
    ):
        raise AppException(
            message="Downloaded content is not an allowed raster image.",
            status_code=422,
            code="INVALID_IMAGE_CONTENT",
        )

    detected_type = _detect_image_format(data)
    if detected_type not in ALLOWED_IMAGE_TYPES:
        raise AppException(
            message="Downloaded file failed magic-byte image verification.",
            status_code=422,
            code="INVALID_IMAGE_CONTENT",
        )

    try:
        if detected_type == "image/png":
            width, height = _inspect_png_dimensions(data)
        elif detected_type == "image/jpeg":
            width, height = _inspect_jpeg_dimensions(data)
        else:
            width, height = _inspect_webp_dimensions(data)
    except (ValueError, struct.error) as exc:
        raise AppException(
            message="Downloaded image has corrupted or malformed headers.",
            status_code=422,
            code="INVALID_IMAGE_CONTENT",
        ) from exc

    if width < 1 or height < 1 or width > max_dimension or height > max_dimension:
        raise AppException(
            message="Downloaded image dimensions exceed permitted safety limits.",
            status_code=422,
            code="IMAGE_DIMENSIONS_EXCEEDED",
        )
    if width * height > max_pixels:
        raise AppException(
            message="Downloaded image pixel count exceeds permitted safety limits.",
            status_code=422,
            code="IMAGE_DIMENSIONS_EXCEEDED",
        )

    return detected_type, width, height


class SafeAssetDownloader:
    """Downloads KIE result images with SSRF, DNS-rebinding, redirect, and size controls."""

    def __init__(
        self,
        *,
        settings: Optional[Settings] = None,
        transport: Optional[httpx.AsyncBaseTransport] = None,
        dns_resolver: Optional[Callable[[str, int], list[Any]]] = None,
        ssl_verify: Any = True,
    ) -> None:
        self._settings = settings or get_settings()
        self._transport = transport
        self._dns_resolver = dns_resolver
        self._ssl_verify = ssl_verify

    async def _resolve_host_ips(self, hostname: str, port: int) -> tuple[str, ...]:
        try:
            if self._dns_resolver is not None:
                records = self._dns_resolver(hostname, port)
            else:
                records = await asyncio.to_thread(
                    socket.getaddrinfo,
                    hostname,
                    port,
                    0,
                    socket.SOCK_STREAM,
                )
        except OSError as exc:
            raise AppException(
                message="Could not resolve external image host.",
                status_code=502,
                code="DOWNLOAD_DNS_RESOLUTION_FAILED",
            ) from exc

        ips: list[str] = []
        for entry in records:
            sockaddr = entry[4] if len(entry) >= 5 else None
            if not sockaddr or not isinstance(sockaddr[0], str):
                continue
            ip_val = sockaddr[0]
            if ip_val not in ips:
                ips.append(ip_val)

        if not ips:
            raise AppException(
                message="Image host returned no resolvable IP addresses.",
                status_code=502,
                code="DOWNLOAD_DNS_RESOLUTION_FAILED",
            )
        return tuple(ips)

    async def _validate_destination(self, raw_url: str) -> tuple[str, str, int, tuple[str, ...]]:
        """Enforce allowlist, HTTPS-only, non-IP hostname, and public DNS resolution."""
        allowed_hosts = self._settings.kie_allowed_download_hosts
        if not allowed_hosts:
            raise AppException(
                message="Generated image downloads are disabled until KIE_ALLOWED_DOWNLOAD_HOSTS is configured.",
                status_code=503,
                code="DOWNLOAD_HOST_ALLOWLIST_UNCONFIGURED",
            )

        trimmed = (raw_url or "").strip()
        if not trimmed or "\\" in trimmed or any(ch.isspace() or ord(ch) < 32 for ch in trimmed):
            raise AppException(
                message="Provider image URL contains disallowed whitespace or control characters.",
                status_code=422,
                code="UNSAFE_DOWNLOAD_URL",
            )

        parsed = urlparse(trimmed)
        if parsed.scheme.lower() != "https" or not parsed.hostname:
            raise AppException(
                message="Only HTTPS provider image URLs are permitted.",
                status_code=422,
                code="UNSAFE_DOWNLOAD_URL",
            )
        if parsed.username or parsed.password:
            raise AppException(
                message="Provider image URL cannot contain embedded credentials.",
                status_code=422,
                code="UNSAFE_DOWNLOAD_URL",
            )
        if parsed.port not in {None, 443}:
            raise AppException(
                message="Non-standard ports are blocked for external image downloads.",
                status_code=422,
                code="UNSAFE_DOWNLOAD_URL",
            )

        hostname = parsed.hostname.lower().rstrip(".")
        try:
            httpx_host = httpx.URL(trimmed).host.lower().rstrip(".")
        except httpx.InvalidURL as exc:
            raise AppException(
                message="Provider image URL could not be parsed safely.",
                status_code=422,
                code="UNSAFE_DOWNLOAD_URL",
            ) from exc
        if httpx_host != hostname:
            raise AppException(
                message="Provider image URL host failed canonicalization check.",
                status_code=422,
                code="UNSAFE_DOWNLOAD_URL",
            )
        if hostname == "localhost" or hostname.endswith(_DISALLOWED_HOST_SUFFIXES):
            raise AppException(
                message="Local or internal download destinations are blocked.",
                status_code=422,
                code="SSRF_BLOCKED_DESTINATION",
            )

        try:
            ipaddress.ip_address(hostname)
            raise AppException(
                message="Direct IP destinations are blocked for external image downloads.",
                status_code=422,
                code="SSRF_BLOCKED_DESTINATION",
            )
        except ValueError:
            pass

        if hostname not in allowed_hosts:
            raise AppException(
                message="Image download host is not in the configured allowlist.",
                status_code=422,
                code="UNTRUSTED_DOWNLOAD_HOST",
            )

        port = parsed.port or 443
        resolved_ips = await self._resolve_host_ips(hostname, port)
        for ip_val in resolved_ips:
            if not _is_public_ip(ip_val):
                raise AppException(
                    message="Resolved destination IP address is not publicly routable.",
                    status_code=422,
                    code="SSRF_BLOCKED_DESTINATION",
                )

        return trimmed, hostname, port, resolved_ips

    @staticmethod
    def _build_pinned_request_params(
        *,
        validated_url: str,
        hostname: str,
        port: int,
        pinned_ip: str,
    ) -> tuple[str, dict[str, str], dict[str, Any]]:
        """Build IP-pinned HTTPS request target preserving SNI hostname and Host header."""
        parsed = urlparse(validated_url)
        ip_host = f"[{pinned_ip}]" if ":" in pinned_ip else pinned_ip
        path_and_query = parsed.path or "/"
        if parsed.query:
            path_and_query = f"{path_and_query}?{parsed.query}"
        request_url = f"https://{ip_host}:{port}{path_and_query}"
        host_header = hostname if port == 443 else f"{hostname}:{port}"
        headers = {
            "Accept": "image/png,image/jpeg,image/webp",
            "Host": host_header,
            "Connection": "close",
        }
        extensions = {"sni_hostname": hostname}
        return request_url, headers, extensions

    @staticmethod
    def _order_validated_ips(resolved_ips: tuple[str, ...]) -> tuple[str, ...]:
        """Prefer IPv4 first while limiting attempts to at most 2 validated public IPs."""
        ipv4 = [ip for ip in resolved_ips if ":" not in ip]
        ipv6 = [ip for ip in resolved_ips if ":" in ip]
        ordered = ipv4 + ipv6
        return tuple(ordered[:2])

    def _create_hop_client(self, timeout: httpx.Timeout) -> httpx.AsyncClient:
        """Create an isolated non-pooled, non-proxied client so redirects re-verify TLS."""
        client_kwargs: dict[str, Any] = {
            "timeout": timeout,
            "follow_redirects": False,
            "trust_env": False,
            "verify": self._ssl_verify,
            "limits": httpx.Limits(max_keepalive_connections=0, max_connections=2),
        }
        if self._transport is not None:
            client_kwargs["transport"] = self._transport
        return httpx.AsyncClient(**client_kwargs)

    async def download_image(self, result_url: str) -> DownloadedImage:
        """Stream, validate, and verify an external KIE image result safely."""
        current_url = result_url
        max_bytes = self._settings.KIE_MAX_DOWNLOAD_BYTES
        max_redirects = self._settings.KIE_MAX_DOWNLOAD_REDIRECTS
        timeout = httpx.Timeout(self._settings.KIE_DOWNLOAD_TIMEOUT_SECONDS)

        for hop in range(max_redirects + 1):
            validated_url, hostname, port, resolved_ips = await self._validate_destination(
                current_url
            )

            ip_candidates = (
                (hostname,) if self._transport is not None else self._order_validated_ips(resolved_ips)
            )
            redirect_next_url: Optional[str] = None

            for ip_idx, candidate_ip in enumerate(ip_candidates):
                if self._transport is not None:
                    request_url = validated_url
                    request_headers = {
                        "Accept": "image/png,image/jpeg,image/webp",
                        "Connection": "close",
                    }
                    request_extensions: dict[str, Any] = {}
                else:
                    request_url, request_headers, request_extensions = (
                        self._build_pinned_request_params(
                            validated_url=validated_url,
                            hostname=hostname,
                            port=port,
                            pinned_ip=candidate_ip,
                        )
                    )

                tmp_path: Optional[Path] = None
                try:
                    async with self._create_hop_client(timeout) as client:
                        async with client.stream(
                            "GET",
                            request_url,
                            headers=request_headers,
                            extensions=request_extensions or None,
                        ) as response:
                            if response.status_code in _REDIRECT_STATUSES:
                                location = response.headers.get("Location")
                                if not location:
                                    raise AppException(
                                        message="External host returned an empty redirect.",
                                        status_code=502,
                                        code="DOWNLOAD_FAILED",
                                    )
                                if hop >= max_redirects:
                                    raise AppException(
                                        message="External image download exceeded maximum redirect limit.",
                                        status_code=422,
                                        code="DOWNLOAD_TOO_MANY_REDIRECTS",
                                    )
                                redirect_next_url = urljoin(validated_url, location.strip())
                                break

                            if response.status_code != 200:
                                logger.warning(
                                    "External download failed HTTP %s for %s.",
                                    response.status_code,
                                    safe_url_for_log(validated_url),
                                )
                                raise AppException(
                                    message="Failed to download generated image from provider.",
                                    status_code=502,
                                    code="DOWNLOAD_FAILED",
                                )

                            declared_mime = (
                                (response.headers.get("Content-Type") or "")
                                .split(";", 1)[0]
                                .strip()
                                .lower()
                            )
                            if declared_mime in _BLOCKED_CONTENT_TYPES:
                                raise AppException(
                                    message="External response content type is not permitted.",
                                    status_code=422,
                                    code="INVALID_IMAGE_CONTENT",
                                )

                            content_length = response.headers.get("Content-Length")
                            if content_length:
                                try:
                                    if int(content_length) > max_bytes:
                                        raise AppException(
                                            message="Generated image exceeds maximum allowed download size.",
                                            status_code=413,
                                            code="DOWNLOAD_TOO_LARGE",
                                        )
                                except ValueError:
                                    pass

                            total_read = 0
                            with tempfile.NamedTemporaryFile(
                                mode="wb",
                                prefix="kie_dl_",
                                suffix=".part",
                                delete=False,
                            ) as tmp_file:
                                tmp_path = Path(tmp_file.name)
                                async for chunk in response.aiter_bytes(chunk_size=65_536):
                                    total_read += len(chunk)
                                    if total_read > max_bytes:
                                        raise AppException(
                                            message="Generated image exceeds maximum allowed download size.",
                                            status_code=413,
                                            code="DOWNLOAD_TOO_LARGE",
                                        )
                                    tmp_file.write(chunk)

                            raw_bytes = tmp_path.read_bytes()
                            detected_type, width, height = validate_image_bytes_and_dimensions(
                                raw_bytes,
                                max_dimension=self._settings.KIE_MAX_IMAGE_DIMENSION,
                                max_pixels=self._settings.KIE_MAX_IMAGE_PIXELS,
                            )
                            return DownloadedImage(
                                data=raw_bytes,
                                content_type=detected_type,
                                width=width,
                                height=height,
                                size_bytes=len(raw_bytes),
                            )
                except (httpx.ConnectError, httpx.ConnectTimeout) as exc:
                    if ip_idx + 1 < len(ip_candidates):
                        continue
                    if isinstance(exc, httpx.ConnectTimeout):
                        raise AppException(
                            message="Timed out connecting to image download host.",
                            status_code=504,
                            code="DOWNLOAD_TIMEOUT",
                        ) from exc
                    raise AppException(
                        message="Failed connecting to external image host.",
                        status_code=502,
                        code="DOWNLOAD_FAILED",
                    ) from exc
                except httpx.TimeoutException as exc:
                    raise AppException(
                        message="Timed out while downloading generated image.",
                        status_code=504,
                        code="DOWNLOAD_TIMEOUT",
                    ) from exc
                except httpx.RequestError as exc:
                    raise AppException(
                        message="Network error while downloading generated image.",
                        status_code=502,
                        code="DOWNLOAD_FAILED",
                    ) from exc
                finally:
                    if tmp_path is not None:
                        tmp_path.unlink(missing_ok=True)

            if redirect_next_url is not None:
                current_url = redirect_next_url
                continue

        raise AppException(
            message="External image download exceeded maximum redirect limit.",
            status_code=422,
            code="DOWNLOAD_TOO_MANY_REDIRECTS",
        )
