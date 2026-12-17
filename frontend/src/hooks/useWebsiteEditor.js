import { useCallback, useEffect, useReducer, useRef } from "react";

import { websiteService } from "@/services/websiteService";
import {
  THEME_PRESET_PALETTES,
  createDefaultPage,
  createDefaultSection,
  duplicateSectionObject,
  sanitizePlainText,
} from "@/utils/editorDefaults";

const MAX_HISTORY = 30;
const COALESCE_MS = 800;
const AUTOSAVE_DELAY_MS = 3000;

function makeSnapshot(state) {
  return {
    website: structuredClone(state.website),
    selectedPageId: state.selectedPageId,
    selectedSectionId: state.selectedSectionId,
  };
}

function pushUndo(state, groupKey = null) {
  const now = Date.now();
  const canCoalesce =
    groupKey &&
    state.lastHistoryGroupKey === groupKey &&
    now - state.lastHistoryTimestamp < COALESCE_MS &&
    state.undoStack.length > 0;

  if (canCoalesce) {
    return {
      undoStack: state.undoStack,
      redoStack: [],
      lastHistoryGroupKey: groupKey,
      lastHistoryTimestamp: now,
    };
  }

  const nextUndo = [...state.undoStack, makeSnapshot(state)].slice(-MAX_HISTORY);
  return {
    undoStack: nextUndo,
    redoStack: [],
    lastHistoryGroupKey: groupKey,
    lastHistoryTimestamp: now,
  };
}

function syncNavigationWithPages(navigation, pages) {
  const validSlugs = new Set(pages.map((p) => p.slug));
  const items = pages.map((p) => ({
    label: p.navigation_label || p.title,
    slug: p.slug,
    page_id: p.page_id,
  }));
  return {
    ...navigation,
    items,
    footer_links: items,
    cta_destination: validSlugs.has(navigation?.cta_destination)
      ? navigation.cta_destination
      : pages[0]?.slug || "/",
  };
}

const initialState = {
  isLoading: true,
  loadError: null,
  website: null,
  generatedThemeSnapshot: null,
  persistedVersion: null,
  versions: [],
  availableSectionTypes: [],
  availableThemePresets: [],
  selectedPageId: null,
  selectedSectionId: null,
  selectedTarget: "section", // "section" | "page" | "theme" | "history"
  viewportMode: "desktop",
  isDirty: false,
  saveStatus: "idle", // "idle" | "saving" | "saved" | "error" | "conflict"
  saveError: null,
  conflictLatestVersion: null,
  undidPastSave: false,
  undoStack: [],
  redoStack: [],
  lastHistoryGroupKey: null,
  lastHistoryTimestamp: 0,
};

function editorReducer(state, action) {
  switch (action.type) {
    case "LOAD_START":
      return { ...state, isLoading: true, loadError: null };

    case "LOAD_SUCCESS": {
      const { website, versions, available_section_types, available_theme_presets } =
        action.payload;
      const firstPage = website.pages?.[0] || null;
      const firstSection = firstPage?.sections?.[0] || null;
      return {
        ...initialState,
        isLoading: false,
        website,
        generatedThemeSnapshot: structuredClone(website.theme),
        persistedVersion: website.version,
        versions: versions || [],
        availableSectionTypes: available_section_types || [],
        availableThemePresets: available_theme_presets || [],
        selectedPageId: firstPage?.page_id || null,
        selectedSectionId: firstSection?.section_id || null,
        selectedTarget: firstSection ? "section" : "page",
        saveStatus: "saved",
      };
    }

    case "LOAD_ERROR":
      return { ...state, isLoading: false, loadError: action.error };

    case "SET_VIEWPORT":
      return { ...state, viewportMode: action.mode };

    case "SET_TARGET":
      return { ...state, selectedTarget: action.target };

    case "SELECT_PAGE": {
      const page = state.website?.pages?.find((p) => p.page_id === action.pageId);
      const firstSection = page?.sections?.[0] || null;
      return {
        ...state,
        selectedPageId: action.pageId,
        selectedSectionId: firstSection?.section_id || null,
        selectedTarget: action.target || (firstSection ? "section" : "page"),
      };
    }

    case "SELECT_PAGE_BY_SLUG": {
      const page = state.website?.pages?.find((p) => p.slug === action.slug);
      if (!page) return state;
      const firstSection = page.sections?.[0] || null;
      return {
        ...state,
        selectedPageId: page.page_id,
        selectedSectionId: firstSection?.section_id || null,
      };
    }

    case "SELECT_SECTION":
      return {
        ...state,
        selectedSectionId: action.sectionId,
        selectedTarget: "section",
      };

    case "UPDATE_SECTION_FIELDS": {
      const history = pushUndo(state, action.groupKey);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === state.selectedPageId);
      const sec = page?.sections.find((s) => s.section_id === action.sectionId);
      if (!sec) return state;

      if (action.title !== undefined) sec.title = sanitizePlainText(action.title);
      if (action.subtitle !== undefined) {
        sec.subtitle = action.subtitle === null ? null : sanitizePlainText(action.subtitle);
      }
      if (action.layout) sec.layout = { ...sec.layout, ...action.layout };
      if (action.style) sec.style = { ...sec.style, ...action.style };
      if (action.content) {
        sec.content = { ...sec.content, ...action.content };
      }

      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "ADD_SECTION": {
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === state.selectedPageId);
      if (!page) return state;

      const newSec = createDefaultSection(action.sectionType, page.sections.length);
      page.sections.push(newSec);

      return {
        ...state,
        ...history,
        website: nextWebsite,
        selectedSectionId: newSec.section_id,
        selectedTarget: "section",
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "DUPLICATE_SECTION": {
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === state.selectedPageId);
      if (!page) return state;

      const idx = page.sections.findIndex((s) => s.section_id === action.sectionId);
      if (idx === -1) return state;

      const dup = duplicateSectionObject(page.sections[idx], idx + 1);
      page.sections.splice(idx + 1, 0, dup);
      page.sections.forEach((s, i) => {
        s.ordering = i;
      });

      return {
        ...state,
        ...history,
        website: nextWebsite,
        selectedSectionId: dup.section_id,
        selectedTarget: "section",
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "DELETE_SECTION": {
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === state.selectedPageId);
      if (!page) return state;

      page.sections = page.sections
        .filter((s) => s.section_id !== action.sectionId)
        .map((s, idx) => ({ ...s, ordering: idx }));

      const nextSelected =
        state.selectedSectionId === action.sectionId
          ? page.sections[0]?.section_id || null
          : state.selectedSectionId;

      return {
        ...state,
        ...history,
        website: nextWebsite,
        selectedSectionId: nextSelected,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "TOGGLE_SECTION_VISIBILITY": {
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === state.selectedPageId);
      const sec = page?.sections.find((s) => s.section_id === action.sectionId);
      if (!sec) return state;

      sec.visibility = sec.visibility === false;

      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "REORDER_SECTIONS": {
      const { fromIndex, toIndex } = action;
      if (fromIndex === toIndex || fromIndex < 0 || toIndex < 0) return state;
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === state.selectedPageId);
      if (!page || toIndex >= page.sections.length) return state;

      const [moved] = page.sections.splice(fromIndex, 1);
      page.sections.splice(toIndex, 0, moved);
      page.sections.forEach((s, i) => {
        s.ordering = i;
      });

      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "UPDATE_PAGE_META": {
      const history = pushUndo(state, action.groupKey);
      const nextWebsite = structuredClone(state.website);
      const page = nextWebsite.pages.find((p) => p.page_id === action.pageId);
      if (!page) return state;

      if (action.fields.title !== undefined) {
        page.title = sanitizePlainText(action.fields.title);
      }
      if (action.fields.navigation_label !== undefined) {
        page.navigation_label = sanitizePlainText(action.fields.navigation_label);
      }
      if (action.fields.seo_title !== undefined) {
        page.seo_title = sanitizePlainText(action.fields.seo_title);
      }
      if (action.fields.seo_description !== undefined) {
        page.seo_description = sanitizePlainText(action.fields.seo_description);
      }
      if (action.fields.slug !== undefined && page.slug !== "/") {
        let nextSlug = action.fields.slug.trim().toLowerCase().replace(/[^a-z0-9\-/]/g, "");
        if (!nextSlug.startsWith("/")) nextSlug = `/${nextSlug}`;
        page.slug = nextSlug || "/page";
      }

      nextWebsite.navigation = syncNavigationWithPages(nextWebsite.navigation, nextWebsite.pages);

      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "UPDATE_NAVIGATION": {
      const history = pushUndo(state, action.groupKey);
      const nextWebsite = structuredClone(state.website);
      const nav = { ...(nextWebsite.navigation || {}) };
      if (action.fields.logo_text !== undefined) {
        nav.logo_text = sanitizePlainText(action.fields.logo_text) || nextWebsite.website_name;
      }
      if (action.fields.cta_label !== undefined) {
        nav.cta_label = sanitizePlainText(action.fields.cta_label);
      }
      if (action.fields.cta_destination !== undefined) {
        nav.cta_destination = action.fields.cta_destination;
      }
      if (action.fields.footer_tagline !== undefined) {
        const cleaned = sanitizePlainText(action.fields.footer_tagline);
        nav.footer_tagline = cleaned || null;
      }
      nextWebsite.navigation = nav;
      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "ADD_PAGE": {
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      const newPage = createDefaultPage(
        action.template,
        nextWebsite.pages,
        nextWebsite.website_name
      );
      nextWebsite.pages.push(newPage);
      nextWebsite.navigation = syncNavigationWithPages(nextWebsite.navigation, nextWebsite.pages);

      return {
        ...state,
        ...history,
        website: nextWebsite,
        selectedPageId: newPage.page_id,
        selectedSectionId: newPage.sections[0]?.section_id || null,
        selectedTarget: "page",
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "DELETE_PAGE": {
      if (state.website.pages.length <= 1) return state;
      const targetPage = state.website.pages.find((p) => p.page_id === action.pageId);
      if (!targetPage || targetPage.slug === "/") return state;

      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      nextWebsite.pages = nextWebsite.pages.filter((p) => p.page_id !== action.pageId);
      nextWebsite.navigation = syncNavigationWithPages(nextWebsite.navigation, nextWebsite.pages);

      const fallbackPage = nextWebsite.pages[0];
      return {
        ...state,
        ...history,
        website: nextWebsite,
        selectedPageId:
          state.selectedPageId === action.pageId ? fallbackPage.page_id : state.selectedPageId,
        selectedSectionId:
          state.selectedPageId === action.pageId
            ? fallbackPage.sections[0]?.section_id || null
            : state.selectedSectionId,
        selectedTarget: "page",
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "UPDATE_THEME": {
      const history = pushUndo(state, action.groupKey);
      const nextWebsite = structuredClone(state.website);
      const t = nextWebsite.theme;

      if (action.preset) {
        const presetData = THEME_PRESET_PALETTES[action.preset];
        if (presetData) {
          t.preset = presetData.preset;
          t.preset_label = presetData.preset_label;
          t.palette = { ...presetData.palette };
          t.typography.heading_font = presetData.heading_font;
          t.typography.body_font = presetData.body_font;
          t.spacing_scale = presetData.spacing_scale;
          t.border_radius = presetData.border_radius;
          t.button_style = presetData.button_style;
          t.card_style = presetData.card_style;
          t.layout_width = presetData.layout_width;
        }
      }
      if (action.palette) {
        t.palette = { ...t.palette, ...action.palette };
      }
      if (action.typography) {
        t.typography = { ...t.typography, ...action.typography };
      }
      if (action.tokens) {
        Object.assign(t, action.tokens);
      }

      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "RESET_THEME": {
      if (!state.generatedThemeSnapshot) return state;
      const history = pushUndo(state);
      const nextWebsite = structuredClone(state.website);
      nextWebsite.theme = structuredClone(state.generatedThemeSnapshot);
      return {
        ...state,
        ...history,
        website: nextWebsite,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "UNDO": {
      if (state.undoStack.length === 0) return state;
      const previous = state.undoStack[state.undoStack.length - 1];
      const nextUndo = state.undoStack.slice(0, -1);
      const nextRedo = [...state.redoStack, makeSnapshot(state)].slice(-MAX_HISTORY);

      const crossedSavedBoundary =
        previous.website.version < state.persistedVersion || !state.isDirty;

      return {
        ...state,
        website: previous.website,
        selectedPageId: previous.selectedPageId,
        selectedSectionId: previous.selectedSectionId,
        undoStack: nextUndo,
        redoStack: nextRedo,
        isDirty: true,
        saveStatus: "idle",
        undidPastSave: state.undidPastSave || crossedSavedBoundary,
      };
    }

    case "REDO": {
      if (state.redoStack.length === 0) return state;
      const next = state.redoStack[state.redoStack.length - 1];
      const nextRedo = state.redoStack.slice(0, -1);
      const nextUndo = [...state.undoStack, makeSnapshot(state)].slice(-MAX_HISTORY);

      return {
        ...state,
        website: next.website,
        selectedPageId: next.selectedPageId,
        selectedSectionId: next.selectedSectionId,
        undoStack: nextUndo,
        redoStack: nextRedo,
        isDirty: true,
        saveStatus: "idle",
      };
    }

    case "SAVE_START":
      return { ...state, saveStatus: "saving", saveError: null };

    case "SAVE_SUCCESS": {
      const savedWebsite = action.website;
      const versions = action.versions || state.versions;
      return {
        ...state,
        website: savedWebsite,
        persistedVersion: savedWebsite.version,
        versions,
        isDirty: false,
        saveStatus: "saved",
        saveError: null,
        conflictLatestVersion: null,
        undidPastSave: false,
      };
    }

    case "SAVE_CONFLICT":
      return {
        ...state,
        saveStatus: "conflict",
        saveError: action.error,
        conflictLatestVersion: action.latestVersion || null,
      };

    case "SAVE_ERROR":
      return {
        ...state,
        saveStatus: "error",
        saveError: action.error,
      };

    default:
      return state;
  }
}

/**
 * Centralized state controller for the Visual Website Editor.
 */
export function useWebsiteEditor(websiteId) {
  const [state, dispatch] = useReducer(editorReducer, initialState);
  const stateRef = useRef(state);
  stateRef.current = state;

  const loadEditor = useCallback(async () => {
    if (!websiteId) return;
    dispatch({ type: "LOAD_START" });
    try {
      const bundle = await websiteService.getEditorBundle(websiteId);
      dispatch({ type: "LOAD_SUCCESS", payload: bundle });
    } catch (err) {
      dispatch({
        type: "LOAD_ERROR",
        error: err?.message || "Unable to load website editor.",
      });
    }
  }, [websiteId]);

  useEffect(() => {
    loadEditor();
  }, [loadEditor]);

  const saveChanges = useCallback(
    async ({ saveSource = "manual_save", changeSummary = null, overrideExpectedVersion = null } = {}) => {
      const current = stateRef.current;
      if (!current.website || current.saveStatus === "saving") return;

      dispatch({ type: "SAVE_START" });
      try {
        const saved = await websiteService.updateWebsite(current.website.website_id, {
          expected_version: overrideExpectedVersion ?? current.persistedVersion,
          website_name: current.website.website_name,
          website_description: current.website.website_description,
          pages: current.website.pages,
          theme: current.website.theme,
          navigation: current.website.navigation,
          save_source: saveSource,
          change_summary: changeSummary,
        });
        const versionsRes = await websiteService.listVersions(current.website.website_id);
        dispatch({
          type: "SAVE_SUCCESS",
          website: saved,
          versions: versionsRes.versions,
        });
      } catch (err) {
        if (err?.status === 409 && err?.code === "VERSION_CONFLICT") {
          dispatch({
            type: "SAVE_CONFLICT",
            error: err.message,
            latestVersion: err.data?.error?.details?.latest_version,
          });
        } else {
          dispatch({
            type: "SAVE_ERROR",
            error: err?.message || "Could not save your changes. Please try again.",
          });
        }
      }
    },
    []
  );

  const restoreVersion = useCallback(async (versionId) => {
    const current = stateRef.current;
    if (!current.website) return;

    dispatch({ type: "SAVE_START" });
    try {
      const restored = await websiteService.restoreVersion(
        current.website.website_id,
        versionId
      );
      const versionsRes = await websiteService.listVersions(current.website.website_id);
      dispatch({
        type: "SAVE_SUCCESS",
        website: restored,
        versions: versionsRes.versions,
      });
    } catch (err) {
      dispatch({
        type: "SAVE_ERROR",
        error: err?.message || "Could not restore selected version.",
      });
    }
  }, []);

  // Debounced auto-save when dirty
  useEffect(() => {
    if (!state.isDirty) return undefined;
    if (state.saveStatus === "saving" || state.saveStatus === "conflict") return undefined;

    const timer = window.setTimeout(() => {
      saveChanges({ saveSource: "auto_save", changeSummary: "Auto-saved draft" });
    }, AUTOSAVE_DELAY_MS);

    return () => window.clearTimeout(timer);
  }, [state.isDirty, state.website, state.saveStatus, saveChanges]);

  // Warn before browser refresh/close with unsaved edits
  useEffect(() => {
    if (!state.isDirty) return undefined;
    const handleBeforeUnload = (event) => {
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", handleBeforeUnload);
    return () => window.removeEventListener("beforeunload", handleBeforeUnload);
  }, [state.isDirty]);

  // Global keyboard undo/redo shortcuts (Ctrl+Z / Ctrl+Shift+Z / Ctrl+Y)
  useEffect(() => {
    const handleKeyDown = (event) => {
      const tag = event.target?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || event.target?.isContentEditable) {
        return;
      }
      const mod = event.ctrlKey || event.metaKey;
      if (!mod) return;
      if (event.key.toLowerCase() === "z" && !event.shiftKey) {
        event.preventDefault();
        dispatch({ type: "UNDO" });
      } else if (
        (event.key.toLowerCase() === "z" && event.shiftKey) ||
        event.key.toLowerCase() === "y"
      ) {
        event.preventDefault();
        dispatch({ type: "REDO" });
      }
    };
    window.addEventListener("keydown", handleKeyDown);
    return () => window.removeEventListener("keydown", handleKeyDown);
  }, []);

  const selectedPage =
    state.website?.pages?.find((p) => p.page_id === state.selectedPageId) ||
    state.website?.pages?.[0] ||
    null;

  const selectedSection =
    selectedPage?.sections?.find((s) => s.section_id === state.selectedSectionId) || null;

  return {
    state,
    dispatch,
    selectedPage,
    selectedSection,
    loadEditor,
    saveChanges,
    restoreVersion,
  };
}
