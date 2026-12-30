<script setup lang="ts">
import { computed, onBeforeUnmount, ref } from "vue";
import {
  THEMES,
  TOKENS_VERSION,
  ZAccordion,
  ZAlert,
  ZBadge,
  ZBreadcrumb,
  ZButton,
  ZCard,
  ZCheckbox,
  ZCodeBlock,
  ZColorPicker,
  ZCommandSearch,
  ZConfirmPopover,
  ZContextMenu,
  ZDialog,
  ZDivider,
  ZDrawer,
  ZDropZone,
  ZEmptyState,
  ZGraphCanvas,
  ZGraphEdge,
  ZGraphGroup,
  ZGraphMarquee,
  ZGraphMinimap,
  ZGraphNode,
  ZGraphPort,
  ZInput,
  ZInspector,
  ZKbd,
  ZLiquidGlass,
  ZList,
  ZLogView,
  ZMenu,
  ZMultiSelect,
  ZNumberInput,
  ZPagination,
  ZPopover,
  ZProgress,
  ZPropertyRow,
  ZRadioGroup,
  ZRangeSlider,
  ZSearchField,
  ZSegmentedControl,
  ZSelect,
  ZSkeleton,
  ZSlider,
  ZSplitButton,
  ZSplitPane,
  ZSidebar,
  ZStatusBar,
  ZStepper,
  ZSwitch,
  ZTable,
  ZTagInput,
  ZTabs,
  ZTextarea,
  ZThemeProvider,
  ZTitleBar,
  ZToastContainer,
  ZToolbar,
  ZTooltip,
  ZTree,
  ZVirtualGrid,
  computeItemsBounds,
  normalizeRect,
  pushToast,
  selectIdsInRect,
  snapPointToGrid,
  usePerformanceGuard,
  useShortcuts,
  type ZBreadcrumbItem,
  type ZCommandSearchItem,
  type ZLogEntry,
  type ZMenuItem,
  type ZSidebarItem,
  type ZTableColumn,
  type ZTreeNode,
  type ZgyQualityMode,
  type ZgyQualityTier,
  type ZgyThemeId,
  type ZLiquidGlassMode,
} from "@zgy-ui/vue";

const theme = ref<ZgyThemeId>("liquid-dark");
const perfGuard = usePerformanceGuard("full");
const qualityMode = ref<ZgyQualityMode>("full");
const quality = computed<ZgyQualityTier>(() =>
  qualityMode.value === "auto" ? perfGuard.tier.value : qualityMode.value,
);
const perfTick = ref(0);
const perfSnap = computed(() => {
  void perfTick.value;
  return perfGuard.snapshot();
});
const liveRafOn = ref(false);
let liveRafId = 0;
let liveLastTs = 0;
const stepLiveRaf = (ts: number) => {
  if (!liveRafOn.value) return;
  if (liveLastTs > 0) {
    perfGuard.recordFrameTime(ts - liveLastTs);
    perfTick.value += 1;
  }
  liveLastTs = ts;
  liveRafId = requestAnimationFrame(stepLiveRaf);
};
const toggleLiveRaf = (on: boolean) => {
  liveRafOn.value = on;
  if (on) {
    qualityMode.value = "auto";
    perfGuard.setMode("auto");
    liveLastTs = 0;
    liveRafId = requestAnimationFrame(stepLiveRaf);
  } else if (liveRafId) {
    cancelAnimationFrame(liveRafId);
    liveRafId = 0;
  }
};
const simulateSlowFrames = () => {
  qualityMode.value = "auto";
  if (perfGuard.mode.value !== "auto") perfGuard.setMode("auto");
  for (let i = 0; i < 5; i += 1) perfGuard.recordFrameTime(48);
  perfTick.value += 1;
};
const simulateFastFrames = () => {
  qualityMode.value = "auto";
  if (perfGuard.mode.value !== "auto") perfGuard.setMode("auto");
  for (let i = 0; i < 8; i += 1) perfGuard.recordFrameTime(8);
  perfTick.value += 1;
};
const resetPerfGuard = () => {
  perfGuard.reset();
  perfTick.value += 1;
};
const onQualityModeChange = (val: string | number | null) => {
  if (!val) return;
  const next = val as ZgyQualityMode;
  qualityMode.value = next;
  perfGuard.setMode(next);
  perfTick.value += 1;
};

// Desktop / Tauri primitives demo state
const drawerOpen = ref(false);
const titleMaximized = ref(false);
const inspectorExposure = ref(0.5);
const inspectorGamma = ref(2.2);
const inspectorDenoise = ref(true);
const contextItems: ZMenuItem[] = [
  { id: "inspect", label: "Open Inspector Drawer", icon: "sliders", shortcut: "I" },
  { id: "add", label: "Add Node", icon: "plus", shortcut: "⌘K" },
  { id: "sep", separator: true },
  { id: "reset-view", label: "Reset Canvas View", icon: "refresh" },
];
const onDemoContextSelect = (item: ZMenuItem) => {
  if (item.id === "inspect") drawerOpen.value = true;
  else if (item.id === "add") pickerOpen.value = true;
  else if (item.id === "reset-view") {
    graphPanX.value = 0;
    graphPanY.value = 0;
    graphZoom.value = 1;
  }
};

// Graph Canvas, Group, Marquee & Minimap state
const graphCanvasRef = ref<InstanceType<typeof ZGraphCanvas> | null>(null);
const graphPanX = ref(0);
const graphPanY = ref(0);
const graphZoom = ref(1);
const groupBox = ref({ x: 14, y: 18, width: 544, height: 226 });
const marquee = ref({ active: false, x1: 0, y1: 0, x2: 0, y2: 0 });
let marqueePid: number | null = null;
const hoveredPortNodeId = ref<string | null>(null);
const selectedNodeIds = ref<string[]>(["fx"]);
const minimapNodes = computed(() =>
  graphNodes.value.map((n) => ({
    id: n.id,
    x: n.x,
    y: n.y,
    width: 220,
    height: n.collapsed ? 42 : 112,
    selected: selectedNodeIds.value.includes(n.id),
    color: n.accent,
  })),
);
const minimapViewport = computed(() => ({
  x: graphPanX.value,
  y: graphPanY.value,
  width: 760,
  height: 430,
  zoom: graphZoom.value,
}));
const onMinimapNavigate = (cx: number, cy: number) => {
  if (graphCanvasRef.value?.centerOn) {
    graphCanvasRef.value.centerOn(cx, cy);
  } else {
    graphPanX.value = Math.round(380 - cx * graphZoom.value);
    graphPanY.value = Math.round(215 - cy * graphZoom.value);
  }
};
const fitGraphView = () => {
  const bounds = computeItemsBounds(
    graphNodes.value.map((n) => ({
      x: n.x,
      y: n.y,
      width: 220,
      height: n.collapsed ? 42 : 112,
    })),
  );
  if (bounds) graphCanvasRef.value?.fitToBounds(bounds, 44);
};
let suppressCanvasClick = false;
let suppressCanvasClickTimer = 0;
const onGraphStageDown = (e: PointerEvent) => {
  if (!e.shiftKey || e.button !== 0) return;
  const el = e.currentTarget as HTMLElement;
  const r = el.getBoundingClientRect();
  marqueePid = e.pointerId;
  el.setPointerCapture?.(e.pointerId);
  marquee.value = { active: true, x1: e.clientX - r.left, y1: e.clientY - r.top, x2: e.clientX - r.left, y2: e.clientY - r.top };
};
const onGroupMove = (_id: string, x: number, y: number) => {
  groupBox.value.x = x;
  groupBox.value.y = y;
};
const onGroupResize = (_id: string, w: number, h: number) => {
  groupBox.value.width = w;
  groupBox.value.height = h;
};
const reducedMotion = ref(false);
const viewportMode = ref<"full" | "tablet" | "narrow">("full");
const page = ref("overview");

// Live optical Liquid Glass stage state
const glassMode = ref<ZLiquidGlassMode>("shader");
const glassDisplacement = ref(54);
const glassAberration = ref(1.8);
const glassBlur = ref(12);
const glassElasticity = ref(0.16);
const lensPos = ref({ x: 148, y: 20 });
const lensDrag = ref<{ pid: number; startX: number; startY: number; origX: number; origY: number } | null>(null);
const glassStageRef = ref<HTMLElement | null>(null);

const onLensDown = (e: PointerEvent) => {
  const el = e.currentTarget as HTMLElement;
  el.setPointerCapture?.(e.pointerId);
  lensDrag.value = {
    pid: e.pointerId,
    startX: e.clientX,
    startY: e.clientY,
    origX: lensPos.value.x,
    origY: lensPos.value.y,
  };
};

const onLensMove = (e: PointerEvent) => {
  const drag = lensDrag.value;
  if (!drag || drag.pid !== e.pointerId) return;
  const stage = glassStageRef.value;
  const maxX = stage ? Math.max(0, stage.clientWidth - 292) : 400;
  const maxY = stage ? Math.max(0, stage.clientHeight - 104) : 140;
  lensPos.value = {
    x: Math.max(0, Math.min(maxX, Math.round(drag.origX + (e.clientX - drag.startX)))),
    y: Math.max(0, Math.min(maxY, Math.round(drag.origY + (e.clientY - drag.startY)))),
  };
};

const onLensUp = (e: PointerEvent) => {
  if (lensDrag.value && lensDrag.value.pid === e.pointerId) {
    lensDrag.value = null;
  }
};

const sidebarItems: ZSidebarItem[] = [
  { id: "overview", label: "Overview", icon: "sparkles" },
  { id: "controls", label: "Controls", icon: "sliders" },
  { id: "layout", label: "Layout & Overlays", icon: "layers" },
  { id: "data", label: "Data & Console", icon: "terminal", badge: "20k" },
  { id: "graph", label: "Node Graph", icon: "node" },
];

const frameStyle = computed(() => {
  if (viewportMode.value === "narrow") return { maxWidth: "380px" };
  if (viewportMode.value === "tablet") return { maxWidth: "740px" };
  return { maxWidth: "1280px" };
});

const themeOptions = [
  { value: "liquid-dark", label: "Liquid Glass" },
  { value: "liquid-light", label: "Liquid Light" },
  { value: "daiqing-dark", label: "Daiqing Dark" },
  { value: "daiqing-light", label: "Daiqing Light" },
  { value: "heritage", label: "Heritage Flat" },
];

const qualityOptions = [
  { value: "auto", label: "Auto (Guard)" },
  { value: "full", label: "Full" },
  { value: "reduced", label: "Reduced" },
  { value: "minimal", label: "Minimal" },
];

// Controls state
const textVal = ref("Shot_040_LookDev");
const noteVal = ref("Unified design tokens drive both Python/PySide and Vue/Tauri renderers.");
const numVal = ref(24.0);
const sliderVal = ref(68);
const searchVal = ref("");
const accentColor = ref("#4D78A8");
const assetTags = ref<string[]>(["hero", "usd", "lookdev"]);
const selectedDepartments = ref<Array<string | number>>(["lookdev", "fx"]);
const departmentOptions = [
  { value: "modeling", label: "Modeling" },
  { value: "rigging", label: "Rigging" },
  { value: "lookdev", label: "LookDev" },
  { value: "fx", label: "FX" },
  { value: "lighting", label: "Lighting" },
];
const frameRange = ref<[number, number]>([1001, 1120]);
const lastPickedFiles = ref<string[]>([]);
const onDemoFiles = (files: File[]) => {
  lastPickedFiles.value = files.map((f) => f.name);
  pushToast({
    title: `${files.length} file${files.length === 1 ? "" : "s"} queued`,
    message: lastPickedFiles.value.slice(0, 3).join(", "),
    tone: "info",
  });
};
const workspaceShowLogs = ref(false);
const selectedGridKey = ref<string | number | null>(0);
const selectedGridKeys = ref<Array<string | number>>([0]);
const demoStep = ref(1);
const demoPage = ref(1);
const demoDensity = ref("standard");
const demoDensityOptions = [
  { value: "compact", label: "Compact" },
  { value: "standard", label: "Standard" },
  { value: "relaxed", label: "Relaxed" },
];
const demoAccordionOpen = ref<string[]>(["tokens"]);
const demoAccordionMultiple = ref(false);
const demoAccordionItems = [
  { id: "tokens", title: "Design Tokens", subtitle: "Single source JSON", icon: "layers" as const, badge: "27" },
  { id: "optics", title: "Optical Quality", subtitle: "Flat themes stay blur-free", icon: "sparkles" as const, badge: "3" },
  { id: "graph", title: "Graph Primitives", subtitle: "Pure visual canvas helpers", icon: "node" as const, badge: "9" },
];
const demoSteps = [
  { id: "tokens", title: "Tokens", description: "Sync JSON" },
  { id: "build", title: "Build", description: "Vue + CSS" },
  { id: "verify", title: "Verify", description: "3 Engines" },
  { id: "release", title: "Release", description: "5 Assets" },
];
const demoSnippet = `import { ZThemeProvider, ZButton } from "@zgy-ui/vue";
import "@zgy-ui/vue/styles.css";

// Scoped theme — zero global CSS pollution
<ZThemeProvider theme="liquid-dark" follow-system>
  <ZButton variant="primary">Run</ZButton>
</ZThemeProvider>`;
const checkA = ref(true);
const checkB = ref(false);
const taskA = ref(true);
const taskB = ref(false);
const switchA = ref(true);
const switchB = ref(false);
const radioVal = ref<string | number>("liquid");
const radioOptions = [
  { value: "liquid", label: "Liquid Glass", description: "Frosted optical layering" },
  { value: "flat", label: "Studio Flat", description: "Solid low-glare surfaces" },
  { value: "locked", label: "System Native", description: "Host reserved", disabled: true },
];
const showBanner = ref(true);
const tableSelected = ref<string | number | null>(0);
const tableColumns: ZTableColumn[] = [
  { key: "id", label: "ID", width: "68px", sortable: true },
  { key: "name", label: "Component", sortable: true },
  { key: "category", label: "Category", width: "110px", sortable: true },
  { key: "rows", label: "DOM Cost", width: "92px", align: "right", sortable: true },
];
const tableRows = Array.from({ length: 1_000 }, (_, i) => ({
  id: i,
  name: `${["ZButton", "ZList", "ZTable", "ZTree", "ZGraphNode"][i % 5]}_${i}`,
  category: ["Core", "Data", "Data", "Hierarchy", "Graph"][i % 5],
  rows: (i % 24) + 1,
}));
const treeSelected = ref<string | null>("cam");
const treeExpanded = ref<string[]>(["scene", "chars"]);
const treeFilter = ref("");
const treeNodes: ZTreeNode[] = [
  {
    id: "scene",
    label: "Workspace Scene",
    icon: "folder",
    children: [
      { id: "cam", label: "Main Camera", icon: "play" },
      {
        id: "chars",
        label: "Characters",
        icon: "layers",
        badge: 2,
        children: [
          { id: "hero", label: "Hero Rig", icon: "node" },
          { id: "crowd", label: "Crowd Proxy", icon: "node", disabled: true },
        ],
      },
      { id: "lights", label: "Studio Lights", icon: "sparkles" },
    ],
  },
];

// Layout & Overlays state
const activeTab = ref("line-a");
const segmentTab = ref("seg-1");
const splitRatio = ref(0.42);
const selectVal = ref<string | number | null>("tauri");
const dialogOpen = ref(false);
const menuItems = ref<ZMenuItem[]>([
  { id: "refresh", label: "Refresh Preview", icon: "refresh", shortcut: "R" },
  { id: "grid", label: "Snap to Grid", checked: true },
  {
    id: "export",
    label: "Export Preset",
    icon: "external",
    children: [
      { id: "export-json", label: "JSON Tokens", shortcut: "J" },
      { id: "export-css", label: "CSS Variables", shortcut: "C" },
    ],
  },
  { id: "sep", separator: true },
  { id: "delete", label: "Reset Workspace", icon: "trash", danger: true },
]);

const groupedHostOptions = [
  { value: "tauri", label: "Tauri Desktop", description: "Vue 3 WebView", group: "Desktop" },
  { value: "standalone", label: "Standalone Python", description: "PySide6", group: "Desktop" },
  { value: "maya", label: "Autodesk Maya", description: "PySide2 / PySide6", group: "DCC Host" },
];

const onMenuSelect = (item: ZMenuItem) => {
  if (item.id === "grid") {
    item.checked = !item.checked;
  }
  pushToast({
    title: item.label || item.id,
    message: item.id === "grid" ? `Snap is now ${item.checked ? "ON" : "OFF"}` : "Menu action triggered",
    tone: item.danger ? "warning" : "info",
  });
};

// Data & Console state
const listQuery = ref("");
const selectedRow = ref<string | number | null>(2);
const selectedRows = ref<Array<string | number>>([2]);
const allRows = Array.from({ length: 20_000 }, (_, i) => ({
  id: i,
  label: `asset_${String(i).padStart(5, "0")}.usd`,
  category: ["Character", "Environment", "LookDev", "FX"][i % 4],
  status: i % 11 === 0 ? "warning" : i % 3 === 0 ? "success" : "neutral",
}));

const filteredRows = computed(() => {
  const q = listQuery.value.trim().toLowerCase();
  if (!q) return allRows;
  return allRows.filter(
    (r) => r.label.toLowerCase().includes(q) || r.category.toLowerCase().includes(q),
  );
});

const logs = ref<ZLogEntry[]>(
  Array.from({ length: 5_000 }, (_, i) => ({
    id: i,
    timestamp: `14:${String(Math.floor(i / 60) % 60).padStart(2, "0")}:${String(i % 60).padStart(2, "0")}`,
    level: i % 25 === 0 ? "error" : i % 7 === 0 ? "warn" : i % 5 === 0 ? "debug" : "info",
    source: ["tokens", "layout", "graph", "renderer"][i % 4],
    message: `Sample console event #${i} — zero per-row backdrop blur`,
  })),
);

const appendLogs = () => {
  const base = logs.value.length;
  const extra: ZLogEntry[] = Array.from({ length: 100 }, (_, i) => ({
    id: base + i,
    timestamp: new Date().toTimeString().slice(0, 8),
    level: i % 20 === 0 ? "error" : i % 6 === 0 ? "warn" : "info",
    source: "live",
    message: `Appended stream entry #${base + i}`,
  }));
  logs.value = [...logs.value, ...extra];
  pushToast({ title: "Appended 100 log entries", tone: "success" });
};

// Node Graph visual primitives state (purely UI — zero workflow/execution logic)
interface DemoNode {
  id: string;
  title: string;
  subtitle: string;
  x: number;
  y: number;
  accent: string;
  status: "idle" | "running" | "success" | "warning" | "error";
  collapsed: boolean;
}
const graphNodes = ref<DemoNode[]>([
  { id: "src", title: "Asset Input", subtitle: "Geometry", x: 28, y: 74, accent: "#6D9BC9", status: "success", collapsed: false },
  { id: "fx", title: "Surface Filter", subtitle: "Subgraph", x: 320, y: 74, accent: "#6FA88E", status: "running", collapsed: false },
  { id: "out", title: "Viewport Out", subtitle: "Display", x: 616, y: 112, accent: "#C9A563", status: "idle", collapsed: false },
]);
const selectedNodeId = ref<string | null>("fx");
const selectedEdgeId = ref<string | null>("e1");
const pickerOpen = ref(false);
const deletedEdges = ref<Set<string>>(new Set());
const draftWire = ref<{ fromId: string; x1: number; y1: number; x2: number; y2: number } | null>(null);

const graphPath = ref<ZBreadcrumbItem[]>([
  { id: "root", label: "Workspace", icon: "layers" },
  { id: "project", label: "Studio Demo" },
  { id: "scene", label: "Shot 040" },
  { id: "lookdev", label: "LookDev" },
  { id: "glass", label: "Glass Core" },
]);

useShortcuts([
  {
    combo: "mod+k",
    handler: () => {
      pickerOpen.value = !pickerOpen.value;
    },
  },
]);

onBeforeUnmount(() => {
  if (liveRafId) {
    cancelAnimationFrame(liveRafId);
    liveRafId = 0;
  }
});

const pickerItems: ZCommandSearchItem[] = [
  { id: "input", label: "Asset Input", category: "Nodes", description: "Visual placeholder node", shortcut: "I", icon: "folder" },
  { id: "filter", label: "Surface Filter", category: "Nodes", description: "Parameter card node", shortcut: "F", icon: "sliders" },
  { id: "merge", label: "Merge Node", category: "Nodes", description: "Multi-input layout node", shortcut: "M", icon: "node" },
  { id: "output", label: "Viewport Out", category: "Nodes", description: "Terminal preview node", shortcut: "O", icon: "play" },
  { id: "theme-liquid", label: "Theme: Liquid Glass", category: "Theme", description: "Switch to frosted optical surface", icon: "sparkles" },
  { id: "theme-daiqing", label: "Theme: Daiqing Flat", category: "Theme", description: "Switch to cool flat palette", icon: "layers" },
  { id: "theme-heritage", label: "Theme: Heritage Flat", category: "Theme", description: "Switch to warm gold flat palette", icon: "layers" },
];

const onNodeDrag = (id: string, delta: { dx: number; dy: number }) => {
  const target = graphNodes.value.find((n) => n.id === id);
  if (!target) return;
  target.x = Math.max(0, target.x + delta.dx);
  target.y = Math.max(0, target.y + delta.dy);
};

const onNodeDragEnd = (id: string) => {
  const target = graphNodes.value.find((n) => n.id === id);
  if (!target) return;
  const next = snapPointToGrid(target.x, target.y, 1);
  target.x = Math.max(0, next.x);
  target.y = Math.max(0, next.y);
};

const addPickerNode = (item: ZCommandSearchItem) => {
  if (item.id === "theme-liquid") {
    theme.value = "liquid-dark";
    pickerOpen.value = false;
    return;
  }
  if (item.id === "theme-daiqing") {
    theme.value = "daiqing-dark";
    pickerOpen.value = false;
    return;
  }
  if (item.id === "theme-heritage") {
    theme.value = "heritage";
    pickerOpen.value = false;
    return;
  }
  const id = `n-${Date.now()}`;
  graphNodes.value.push({
    id,
    title: item.label,
    subtitle: item.category || "Node",
    x: 160 + (graphNodes.value.length % 4) * 40,
    y: 220 + (graphNodes.value.length % 3) * 28,
    accent: "#4D78A8",
    status: "idle",
    collapsed: false,
  });
  selectedNodeId.value = id;
  selectedNodeIds.value = [id];
  page.value = "graph";
  pickerOpen.value = false;
  pushToast({ title: `Added "${item.label}"`, message: "Visual node primitive only", tone: "info" });
};

const onBreadcrumbSelect = (_item: ZBreadcrumbItem, index: number) => {
  graphPath.value = graphPath.value.slice(0, index + 1);
};

const drillIntoSubgraph = () => {
  if (graphPath.value.length < 8) {
    graphPath.value.push({ id: `sub-${graphPath.value.length}`, label: `Subgraph ${graphPath.value.length}` });
  }
};

interface EdgeLink {
  id: string;
  from: string;
  to: string;
  active?: boolean;
  label?: string;
}
const edgeLinks = ref<EdgeLink[]>([
  { id: "e1", from: "src", to: "fx", active: true, label: "data" },
  { id: "e2", from: "fx", to: "out", active: false, label: "out" },
]);

const edgeCoords = computed(() => {
  const map = new Map(graphNodes.value.map((n) => [n.id, n]));
  const list = [];
  for (const link of edgeLinks.value) {
    if (deletedEdges.value.has(link.id)) continue;
    const a = map.get(link.from);
    const b = map.get(link.to);
    if (!a || !b) continue;
    list.push({
      id: link.id,
      from: link.from,
      to: link.to,
      x1: a.x + 220,
      y1: a.y + (a.collapsed ? 22 : 62),
      x2: b.x,
      y2: b.y + (b.collapsed ? 22 : 62),
      active: link.active,
      label: link.label,
    });
  }
  return list;
});

const onDeleteEdge = (id: string) => {
  deletedEdges.value = new Set([...deletedEdges.value, id]);
  if (selectedEdgeId.value === id) selectedEdgeId.value = null;
  pushToast({
    title: `Removed wire ${id}`,
    tone: "warning",
    action: {
      label: "Undo",
      onClick: () => {
        const next = new Set(deletedEdges.value);
        next.delete(id);
        deletedEdges.value = next;
      },
    },
  });
};

const onWireStart = (nodeId: string, portId: string) => {
  const node = graphNodes.value.find((n) => n.id === nodeId);
  if (!node) return;
  draftWire.value = {
    fromId: nodeId,
    x1: node.x + 220,
    y1: node.y + 62,
    x2: node.x + 220,
    y2: node.y + 62,
  };
  void portId;
};

const onWireEnd = (targetNodeId: string) => {
  const pending = draftWire.value;
  draftWire.value = null;
  if (!pending || pending.fromId === targetNodeId) return;
  const exists = edgeLinks.value.some(
    (e) => e.from === pending.fromId && e.to === targetNodeId && !deletedEdges.value.has(e.id),
  );
  if (exists) return;
  const id = `e-${Date.now()}`;
  edgeLinks.value.push({ id, from: pending.fromId, to: targetNodeId, label: "wire" });
  selectedEdgeId.value = id;
  pushToast({
    title: "Connected wire",
    message: `${pending.fromId} → ${targetNodeId}`,
    tone: "success",
    action: {
      label: "Undo",
      onClick: () => {
        edgeLinks.value = edgeLinks.value.filter((e) => e.id !== id);
      },
    },
  });
};

const onCanvasMove = (e: PointerEvent) => {
  if (marquee.value.active && marqueePid === e.pointerId) {
    const r = (e.currentTarget as HTMLElement).getBoundingClientRect();
    marquee.value = { ...marquee.value, x2: e.clientX - r.left, y2: e.clientY - r.top };
    return;
  }
  if (!draftWire.value) return;
  const stage = e.currentTarget as HTMLElement;
  const r = stage.getBoundingClientRect();
  draftWire.value = {
    ...draftWire.value,
    x2: (e.clientX - r.left - graphPanX.value) / graphZoom.value,
    y2: (e.clientY - r.top - graphPanY.value) / graphZoom.value,
  };
};

const onCanvasUp = (e?: PointerEvent) => {
  draftWire.value = null;
  if (marquee.value.active) {
    const el = e?.currentTarget as HTMLElement | null;
    if (e && marqueePid !== null && el?.hasPointerCapture?.(marqueePid)) {
      el.releasePointerCapture(marqueePid);
    }
    const worldRect = normalizeRect(
      (marquee.value.x1 - graphPanX.value) / graphZoom.value,
      (marquee.value.y1 - graphPanY.value) / graphZoom.value,
      (marquee.value.x2 - graphPanX.value) / graphZoom.value,
      (marquee.value.y2 - graphPanY.value) / graphZoom.value,
    );
    if (worldRect.width > 4 || worldRect.height > 4) {
      const hits = selectIdsInRect(
        graphNodes.value.map((n) => ({
          id: n.id,
          x: n.x,
          y: n.y,
          width: 220,
          height: n.collapsed ? 42 : 112,
        })),
        worldRect,
      );
      selectedNodeIds.value = hits;
      selectedNodeId.value = hits[0] ?? null;
      if (e?.type !== "pointercancel") {
        suppressCanvasClick = true;
        if (suppressCanvasClickTimer) clearTimeout(suppressCanvasClickTimer);
        suppressCanvasClickTimer = window.setTimeout(() => {
          suppressCanvasClick = false;
          suppressCanvasClickTimer = 0;
        }, 0);
      }
    }
    marquee.value = { ...marquee.value, active: false };
    marqueePid = null;
  }
};

const onCanvasClick = () => {
  if (suppressCanvasClick) {
    suppressCanvasClick = false;
    if (suppressCanvasClickTimer) {
      clearTimeout(suppressCanvasClickTimer);
      suppressCanvasClickTimer = 0;
    }
    return;
  }
  selectedNodeId.value = null;
  selectedNodeIds.value = [];
  selectedEdgeId.value = null;
};

const swatches = computed(() => {
  const c = THEMES[theme.value].colors;
  return [
    ["canvas", c.canvas],
    ["surface", c.surface],
    ["panel", c.panel],
    ["accent", c.accent],
    ["good", c.good],
    ["warn", c.warn],
    ["danger", c.danger],
    ["text", c.text],
  ];
});
</script>

<template>
  <ZThemeProvider
    class="demo-shell"
    :theme="theme"
    :quality="quality"
    :reduced-motion="reducedMotion"
    ambient
  >
    <div class="demo-frame" :style="frameStyle">
      <ZToolbar aria-label="Showcase controls">
        <template #start>
          <div class="demo-brand">
            <div class="demo-brand__mark">Z</div>
            <div>
              <div class="demo-brand__title">Zgy UI Kit</div>
              <div class="demo-brand__sub">v{{ TOKENS_VERSION }} · Vue 3 + Tauri Design System</div>
            </div>
          </div>
        </template>
        <template #end>
          <div style="width: 140px">
            <ZSelect
              :model-value="theme"
              :options="themeOptions"
              aria-label="Theme"
              @update:model-value="(v) => v && (theme = v as ZgyThemeId)"
            />
          </div>
          <div style="width: 128px">
            <ZSelect
              :model-value="qualityMode"
              :options="qualityOptions"
              aria-label="Quality tier"
              @update:model-value="onQualityModeChange"
            />
          </div>
          <ZSwitch v-model="reducedMotion" size="sm" label="Reduce Motion" />
          <ZButton
            size="sm"
            variant="ghost"
            :active="viewportMode === 'full'"
            @click="viewportMode = 'full'"
          >
            Full
          </ZButton>
          <ZButton
            size="sm"
            variant="ghost"
            :active="viewportMode === 'tablet'"
            @click="viewportMode = 'tablet'"
          >
            740
          </ZButton>
          <ZButton
            size="sm"
            variant="ghost"
            :active="viewportMode === 'narrow'"
            @click="viewportMode = 'narrow'"
          >
            380
          </ZButton>
        </template>
      </ZToolbar>

      <div class="demo-body" :class="{ 'demo-body--compact': viewportMode === 'narrow' }">
        <ZSidebar
          v-model="page"
          :items="sidebarItems"
          :orientation="viewportMode === 'narrow' ? 'horizontal' : 'auto'"
          aria-label="Sections"
        />

        <main class="demo-main">
          <Transition name="zgy-page" mode="out-in">
          <!-- OVERVIEW -->
          <div v-if="page === 'overview'" key="overview" class="demo-stack">
            <div class="demo-grid">
              <ZCard variant="stat" title="Active Renderer">
                <div class="demo-stat">Vue 3 + TS</div>
                <div class="demo-label">Zero PySide / DCC runtime dependency</div>
              </ZCard>
              <ZCard variant="stat" title="Material Mode">
                <div class="demo-stat">{{ theme === "liquid-dark" ? "Liquid Dark" : theme === "liquid-light" ? "Liquid Light" : "Flat" }}</div>
                <div class="demo-label">Quality tier: {{ quality }} ({{ qualityMode }})</div>
              </ZCard>
              <ZCard variant="stat" title="Virtual List">
                <div class="demo-stat">20,000 rows</div>
                <div class="demo-label">~22 mounted DOM rows at any scroll offset</div>
              </ZCard>
            </div>

            <ZCard
              title="Liquid Glass Optical Engine"
              subtitle="Cached SDF rounded-bevel SVG feDisplacementMap + 3-channel RGB dispersion + spring elasticity (drag the lens)"
            >
              <template #actions>
                <ZButton
                  size="sm"
                  variant="ghost"
                  :active="glassMode === 'shader'"
                  @click="glassMode = 'shader'"
                >
                  Shader
                </ZButton>
                <ZButton
                  size="sm"
                  variant="ghost"
                  :active="glassMode === 'standard'"
                  @click="glassMode = 'standard'"
                >
                  Standard
                </ZButton>
                <ZButton
                  size="sm"
                  variant="ghost"
                  :active="glassMode === 'prominent'"
                  @click="glassMode = 'prominent'"
                >
                  Prominent
                </ZButton>
              </template>

              <div ref="glassStageRef" class="demo-glass-stage">
                <div class="demo-glass-stage__rings" aria-hidden="true" />
                <div class="demo-glass-stage__bars" aria-hidden="true">
                  <span style="background: linear-gradient(90deg, #5ba4f5, #9bd0ff)" />
                  <span style="background: linear-gradient(90deg, #6fa88e, #c9a563)" />
                  <span style="background: linear-gradient(90deg, #c4747c, #7c93b8)" />
                </div>
                <div class="demo-glass-stage__copy" aria-hidden="true">
                  <div class="demo-glass-stage__kicker">SNELL REFRACTION · SDF BEZEL · RGB DISPERSION</div>
                  <div class="demo-glass-stage__headline">Optical Liquid Glass</div>
                  <div class="demo-glass-stage__sub">Drag the lens over lines, spectrum bars, and typography to inspect live edge bending.</div>
                </div>

                <div
                  class="demo-glass-lens-wrap"
                  :style="{ transform: `translate3d(${lensPos.x}px, ${lensPos.y}px, 0)` }"
                  @pointerdown="onLensDown"
                  @pointermove="onLensMove"
                  @pointerup="onLensUp"
                  @pointercancel="onLensUp"
                >
                  <ZLiquidGlass
                    :mode="glassMode"
                    :displacement-scale="glassDisplacement"
                    :aberration-intensity="glassAberration"
                    :blur-amount="glassBlur"
                    :elasticity="glassElasticity"
                    :corner-radius="26"
                    interactive
                    class="demo-glass-lens"
                  >
                    <div class="demo-glass-lens__inner">
                      <span class="demo-glass-lens__badge">LIVE</span>
                      <div>
                        <div class="demo-glass-lens__title">Refractive Lens</div>
                        <div class="demo-glass-lens__meta">{{ glassMode }} · scale {{ glassDisplacement }} · rgb {{ glassAberration.toFixed(1) }}</div>
                      </div>
                    </div>
                  </ZLiquidGlass>
                </div>

                <div class="demo-glass-pills">
                  <ZLiquidGlass
                    :mode="glassMode"
                    :displacement-scale="Math.round(glassDisplacement * 0.72)"
                    :aberration-intensity="glassAberration"
                    :blur-amount="Math.max(4, glassBlur - 2)"
                    :elasticity="glassElasticity"
                    :corner-radius="999"
                    interactive
                    @click="pushToast({ title: 'Optical Action', message: 'Elastic spring pill pressed', tone: 'info' })"
                  >
                    <span class="demo-glass-pill">Elastic Pill</span>
                  </ZLiquidGlass>
                  <ZLiquidGlass
                    :mode="glassMode"
                    :displacement-scale="Math.round(glassDisplacement * 0.72)"
                    :aberration-intensity="glassAberration"
                    :blur-amount="Math.max(4, glassBlur - 2)"
                    :elasticity="glassElasticity"
                    :corner-radius="999"
                    interactive
                    @click="lensPos = { x: 148, y: 20 }"
                  >
                    <span class="demo-glass-pill">Center Lens</span>
                  </ZLiquidGlass>
                </div>
              </div>

              <div class="demo-grid">
                <ZSlider v-model="glassDisplacement" :min="0" :max="120" :default-value="54" show-value aria-label="Displacement scale" />
                <ZSlider v-model="glassAberration" :min="0" :max="4" :step="0.1" :default-value="1.8" show-value aria-label="Chromatic aberration" />
                <ZSlider v-model="glassBlur" :min="0" :max="24" :default-value="12" show-value aria-label="Blur amount" />
                <ZSlider v-model="glassElasticity" :min="0" :max="0.4" :step="0.02" :default-value="0.16" show-value aria-label="Elasticity" />
              </div>
              <div class="demo-glass-labels">
                <span>Displacement: <strong>{{ glassDisplacement }}</strong></span>
                <span>Aberration: <strong>{{ glassAberration.toFixed(1) }}</strong></span>
                <span>Blur: <strong>{{ glassBlur }}px</strong></span>
                <span>Elasticity: <strong>{{ glassElasticity.toFixed(2) }}</strong></span>
              </div>
            </ZCard>

            <ZCard
              title="Adaptive Performance Guard"
              subtitle="Zero-idle-timer hysteresis guard mirroring Python PerformanceGuard (live rAF is opt-in)"
            >
              <template #actions>
                <ZBadge :tone="perfSnap.tier === 'full' ? 'success' : perfSnap.tier === 'reduced' ? 'warning' : 'danger'" dot>
                  tier: {{ perfSnap.tier }}
                </ZBadge>
              </template>
              <div class="demo-glass-labels">
                <span>mode: <strong>{{ perfSnap.mode }}</strong></span>
                <span>samples: <strong>{{ perfSnap.sampleCount }}</strong></span>
                <span>median: <strong>{{ perfSnap.medianMs }} ms</strong></span>
                <span>p95: <strong>{{ perfSnap.p95Ms }} ms</strong></span>
                <span>downgrades: <strong>{{ perfSnap.downgrades }}</strong></span>
                <span>recoveries: <strong>{{ perfSnap.recoveries }}</strong></span>
              </div>
              <div class="demo-row">
                <ZSwitch :model-value="liveRafOn" size="sm" label="Live rAF Monitor" @update:model-value="toggleLiveRaf" />
                <ZButton size="sm" variant="secondary" @click="simulateSlowFrames">Simulate 5× Slow (48ms)</ZButton>
                <ZButton size="sm" variant="secondary" @click="simulateFastFrames">Simulate 8× Fast (8ms)</ZButton>
                <ZButton size="sm" variant="ghost" @click="resetPerfGuard">Reset Guard</ZButton>
              </div>
            </ZCard>

            <ZCard
              title="One Design System, Two Native Renderers"
              subtitle="Shared canonical tokens drive both Python/PySide (zgy_ui) and Web/Vue (@zgy-ui/vue)"
            >
              <div class="demo-row">
                <ZBadge tone="info" dot>Tokens v{{ TOKENS_VERSION }}</ZBadge>
                <ZBadge tone="success" dot>WCAG Keyboard Focus</ZBadge>
                <ZBadge tone="warning">Liquid Glass Optical</ZBadge>
                <ZBadge tone="danger">Zero Global CSS</ZBadge>
              </div>
              <ZProgress :value="sliderVal" :max="100" show-label shimmer />
              <div class="demo-swatch-grid">
                <div v-for="[name, color] in swatches" :key="name" class="demo-swatch">
                  <div class="demo-swatch__chip" :style="{ background: color }" />
                  <span class="demo-swatch__name">{{ name }}</span>
                </div>
              </div>
              <ZAlert
                v-if="showBanner"
                tone="info"
                title="Design Token Parity Active"
                description="Both Python/PySide and Vue/Tauri packages consume the same design-tokens/tokens.json source."
                closable
                @close="showBanner = false"
              />
              <ZSkeleton variant="text" :lines="2" />
            </ZCard>

            <ZCard title="Release Flow & Quick Integration" subtitle="ZStepper, ZPagination & ZCodeBlock">
              <ZStepper v-model:current="demoStep" :steps="demoSteps" clickable />
              <ZDivider />
              <ZCodeBlock title="Quick Start" language="ts" :code="demoSnippet" />
              <ZDivider />
              <ZPagination v-model:page="demoPage" :page-size="20" :total="240" />
            </ZCard>
          </div>

          <!-- CONTROLS -->
          <div v-else-if="page === 'controls'" key="controls" class="demo-stack">
            <div class="demo-grid">
              <ZCard title="Buttons & Feedback" subtitle="Pointer specular in Liquid Glass, crisp flat keycaps otherwise">
                <div class="demo-row">
                  <ZButton variant="primary" icon="play" @click="pushToast({ title: 'Primary action', tone: 'success' })">Primary</ZButton>
                  <ZButton variant="secondary">Secondary</ZButton>
                  <ZButton variant="accent-outline">Outline</ZButton>
                  <ZButton variant="ghost">Ghost</ZButton>
                  <ZButton variant="danger">Danger</ZButton>
                  <ZButton disabled>Disabled</ZButton>
                  <ZButton loading>Loading</ZButton>
                  <ZSplitButton
                    label="Export"
                    icon="external"
                    :items="[
                      { id: 'exp-usd', label: 'Export USD', shortcut: 'U' },
                      { id: 'exp-json', label: 'Export JSON', shortcut: 'J' },
                    ]"
                    @click="pushToast({ title: 'Primary Export triggered', tone: 'success' })"
                    @select="(item) => pushToast({ title: item.label || item.id, tone: 'info' })"
                  />
                  <ZConfirmPopover
                    title="Clear staged items?"
                    description="Lightweight inline confirmation without blocking the window."
                    confirm-label="Clear"
                    tone="danger"
                    @confirm="pushToast({ title: 'Cleared', tone: 'warning' })"
                  >
                    <ZButton variant="secondary" icon="trash">Clear…</ZButton>
                  </ZConfirmPopover>
                </div>
                <ZDivider />
                <div class="demo-row">
                  <ZKbd :keys="['Ctrl', 'K']" />
                  <span class="demo-label">Open Command Palette via <code>useShortcuts</code></span>
                </div>
                <ZDivider />
                <div class="demo-row">
                  <ZSwitch v-model="switchA" label="Hardware Transform" />
                  <ZSwitch v-model="switchB" label="Auto-Save" />
                  <ZSwitch :model-value="true" disabled label="Locked" />
                </div>
              </ZCard>

              <ZCard title="Inputs & Numeric Controls">
                <div class="demo-stack">
                  <ZSearchField v-model="searchVal" placeholder="Search assets…" shortcut="⌘K" />
                  <ZInput v-model="textVal" clearable placeholder="Asset name" />
                  <ZNumberInput
                    v-model="numVal"
                    label="Frame Rate"
                    :min="0"
                    :max="120"
                    :step="1"
                    :precision="1"
                    unit="fps"
                  />
                  <ZSlider
                    v-model="sliderVal"
                    :min="0"
                    :max="100"
                    :default-value="68"
                    :marks="[0, 25, 50, 75, 100]"
                    show-value
                    aria-label="Opacity"
                  />
                  <ZTextarea v-model="noteVal" :rows="3" />
                </div>
              </ZCard>
            </div>

            <ZCard title="Checkboxes & Task Rows" collapsible>
              <div class="demo-row">
                <ZCheckbox v-model="checkA" label="Include tokens" />
                <ZCheckbox v-model="checkB" label="Verbose output" />
                <ZCheckbox :model-value="false" indeterminate label="Partial group" />
                <ZCheckbox :model-value="true" disabled label="Disabled checked" />
              </div>
              <div class="demo-stack">
                <ZCheckbox v-model="taskA" variant="task" label="Synchronize design-tokens/tokens.json across Python and Web" />
                <ZCheckbox v-model="taskB" variant="task" label="Verify narrow-screen layout at 380px viewport width" />
              </div>
              <ZDivider />
              <ZRadioGroup v-model="radioVal" :options="radioOptions" orientation="horizontal" variant="card" />
            </ZCard>

            <ZCard title="Tool Parameter Controls" subtitle="Pure-UI color picker, multi-tag input, and visual file drop target">
              <div class="demo-grid">
                <div class="demo-stack">
                  <div class="demo-row">
                    <ZColorPicker v-model="accentColor" label="Tint" />
                    <span class="demo-color-preview" :style="{ backgroundColor: accentColor }" />
                  </div>
                  <ZTagInput v-model="assetTags" placeholder="Add tag…" />
                  <ZMultiSelect
                    v-model="selectedDepartments"
                    :options="departmentOptions"
                    placeholder="Select departments…"
                    aria-label="Departments"
                  />
                  <ZRangeSlider
                    v-model="frameRange"
                    :min="1001"
                    :max="1200"
                    :min-gap="10"
                    aria-label="Frame range"
                  />
                </div>
                <div class="demo-stack">
                  <ZDropZone
                    title="Drop USD / Texture files"
                    description="Pure visual target — zero file IO or uploads"
                    compact
                    @drop-files="onDemoFiles"
                    @select-files="onDemoFiles"
                  />
                  <span v-if="lastPickedFiles.length" class="demo-label">
                    Queued: {{ lastPickedFiles.join(", ") }}
                  </span>
                </div>
              </div>
            </ZCard>

            <ZCard title="Segmented Control & Accordion" subtitle="Spring-driven radiogroup and controlled/uncontrolled collapsible sections">
              <div class="demo-stack">
                <div class="demo-row" style="justify-content:space-between;flex-wrap:wrap;gap:10px;">
                  <ZSegmentedControl
                    v-model="demoDensity"
                    :options="demoDensityOptions"
                    aria-label="Accordion density"
                  />
                  <ZSwitch v-model="demoAccordionMultiple" label="Allow multiple open" />
                </div>
                <ZAccordion
                  v-model="demoAccordionOpen"
                  :items="demoAccordionItems"
                  :multiple="demoAccordionMultiple"
                  :dense="demoDensity === 'compact'"
                >
                  <template #item-tokens>
                    Shared tokens in <code>design-tokens/tokens.json</code> drive both Web CSS variables and Python QSS palettes.
                  </template>
                  <template #item-optics>
                    Liquid themes degrade gracefully across <code>full</code>, <code>reduced</code>, and <code>minimal</code> while flat themes remain strictly blur-free.
                  </template>
                  <template #item-graph>
                    Minimap navigation now respects SVG <code>xMidYMid meet</code> letterboxing and exposes <code>centerOn()</code> + grid snapping helpers.
                  </template>
                </ZAccordion>
              </div>
            </ZCard>
          </div>

          <!-- LAYOUT & OVERLAYS -->
          <div v-else-if="page === 'layout'" key="layout" class="demo-stack">
            <ZCard title="Tabs, Menus, Dialogs & Tooltips">
              <ZTabs
                v-model="activeTab"
                :items="[
                  { id: 'line-a', label: 'Inspector', icon: 'sliders' },
                  { id: 'line-b', label: 'Parameters', icon: 'sparkles' },
                  { id: 'line-c', label: 'Disabled', disabled: true },
                ]"
              >
                <div class="demo-row">
                  <ZTabs
                    v-model="segmentTab"
                    variant="segment"
                    :items="[
                      { id: 'seg-1', label: 'Day' },
                      { id: 'seg-2', label: 'Week' },
                      { id: 'seg-3', label: 'Month' },
                    ]"
                  />
                  <ZMenu :items="menuItems" @select="onMenuSelect">
                    <ZButton icon="menu">Actions Menu</ZButton>
                  </ZMenu>
                  <ZButton variant="primary" @click="dialogOpen = true">Open Dialog</ZButton>
                  <ZPopover title="Material Summary">
                    <ZButton variant="secondary" icon="sparkles">Popover</ZButton>
                    <template #content="{ close }">
                      <div class="demo-stack">
                        <span class="demo-label">Floating glass popover inherits scoped theme tokens cleanly.</span>
                        <ZButton size="sm" variant="primary" @click="close()">Done</ZButton>
                      </div>
                    </template>
                  </ZPopover>
                  <ZTooltip text="Tooltip teleports cleanly with inherited scoped theme tokens.">
                    <ZButton variant="ghost" icon="info">Hover Tooltip</ZButton>
                  </ZTooltip>
                  <ZButton
                    variant="accent-outline"
                    @click="pushToast({ title: 'Synced', message: 'Toast inherits current theme', tone: 'info' })"
                  >
                    Trigger Toast
                  </ZButton>
                </div>
              </ZTabs>
            </ZCard>

            <ZCard title="Responsive Split Pane" subtitle="Auto-stacks vertically below 480px; double-click handle to reset">
              <div style="min-height: 224px">
                <ZSplitPane v-model="splitRatio">
                  <template #first>
                    <ZCard variant="inset" title="Target Host" :padded="true">
                      <ZSelect
                        v-model="selectVal"
                        searchable
                        clearable
                        :options="groupedHostOptions"
                      />
                    </ZCard>
                  </template>
                  <template #second>
                    <ZEmptyState
                      title="Clean Pane Separation"
                      description="Drag the center handle or press ArrowLeft / ArrowRight when focused."
                      action-label="Show Toast"
                      @action="pushToast({ title: `Ratio: ${(splitRatio * 100).toFixed(0)}%` })"
                    />
                  </template>
                </ZSplitPane>
              </div>
            </ZCard>

            <ZCard title="Desktop & Tauri Primitives" subtitle="ZTitleBar, ZDrawer, ZContextMenu, ZInspector & ZPropertyRow">
              <ZTitleBar
                title="Zgy Studio"
                subtitle="Frameless Window Shell"
                :maximized="titleMaximized"
                @minimize="pushToast({ title: 'Minimize requested', tone: 'info' })"
                @maximize="titleMaximized = !titleMaximized"
                @close="pushToast({ title: 'Close requested', tone: 'warning' })"
              />
              <div class="demo-grid">
                <ZInspector title="Render Properties" badge="3" subtitle="Modified dots & reset">
                  <ZPropertyRow label="Exposure" :modified="inspectorExposure !== 0" resettable @reset="inspectorExposure = 0">
                    <ZNumberInput v-model="inspectorExposure" :step="0.1" label="EV" />
                  </ZPropertyRow>
                  <ZPropertyRow label="Gamma" :modified="inspectorGamma !== 2.2" resettable @reset="inspectorGamma = 2.2">
                    <ZNumberInput v-model="inspectorGamma" :step="0.1" :min="0.5" :max="4" label="γ" />
                  </ZPropertyRow>
                  <ZPropertyRow label="Denoise" :modified="!inspectorDenoise" resettable @reset="inspectorDenoise = true">
                    <ZSwitch v-model="inspectorDenoise" size="sm" :label="inspectorDenoise ? 'On' : 'Off'" />
                  </ZPropertyRow>
                </ZInspector>
                <ZContextMenu :items="contextItems" @select="onDemoContextSelect">
                  <ZCard variant="inset" title="Context Menu Zone" subtitle="Right-click or press Shift+F10">
                    <div class="demo-row">
                      <ZButton variant="primary" @click="drawerOpen = true">Open Drawer</ZButton>
                      <ZButton variant="secondary" @click="pickerOpen = true">Command Palette</ZButton>
                    </div>
                  </ZCard>
                </ZContextMenu>
              </div>
            </ZCard>

            <ZCard title="Multi-Pane Studio Workspace" subtitle="Tree hierarchy + preview + inspector + toggleable console strip">
              <template #actions>
                <ZButton size="sm" variant="ghost" :active="workspaceShowLogs" @click="workspaceShowLogs = !workspaceShowLogs">
                  {{ workspaceShowLogs ? "Hide Logs" : "Show Logs" }}
                </ZButton>
              </template>
              <div class="demo-workspace">
                <div class="demo-workspace__pane">
                  <ZTree
                    v-model:selected-key="treeSelected"
                    v-model:expanded-keys="treeExpanded"
                    :nodes="treeNodes"
                  />
                </div>
                <div class="demo-workspace__preview">
                  <div class="demo-workspace__orb" :style="{ background: `radial-gradient(circle at 35% 30%, #ffffff, ${accentColor} 46%, #132234 100%)` }" />
                  <span class="demo-label">Selected: {{ treeSelected || "none" }} · Tint {{ accentColor }}</span>
                </div>
                <ZInspector title="Inspector" badge="2">
                  <ZPropertyRow label="Exposure" :modified="inspectorExposure !== 0" resettable @reset="inspectorExposure = 0">
                    <ZNumberInput v-model="inspectorExposure" :step="0.1" label="EV" />
                  </ZPropertyRow>
                  <ZPropertyRow label="Denoise" :modified="!inspectorDenoise" resettable @reset="inspectorDenoise = true">
                    <ZSwitch v-model="inspectorDenoise" size="sm" :label="inspectorDenoise ? 'On' : 'Off'" />
                  </ZPropertyRow>
                </ZInspector>
              </div>
              <div v-if="workspaceShowLogs" style="margin-top: 10px">
                <ZLogView :entries="logs.slice(-60)" :height="140" />
              </div>
            </ZCard>
          </div>

          <!-- DATA & CONSOLE -->
          <div v-else-if="page === 'data'" key="data" class="demo-stack">
            <ZCard title="Virtualized 20,000-Row List" subtitle="Constant DOM window; Ctrl/Shift multi-select; zero per-row blur">
              <template #actions>
                <ZBadge tone="info">{{ selectedRows.length }} selected</ZBadge>
              </template>
              <ZSearchField v-model="listQuery" placeholder="Filter 20,000 assets…" />
              <ZList
                v-model:selected-key="selectedRow"
                v-model:selected-keys="selectedRows"
                multiple
                :items="filteredRows"
                :height="240"
                :item-height="34"
                empty-title="No matching assets"
                empty-description="Try clearing your search filter."
              >
                <template #item="{ item }">
                  <div class="demo-list-row">
                    <span class="demo-list-row__name">{{ item.label }}</span>
                    <ZBadge :tone="item.status === 'success' ? 'success' : item.status === 'warning' ? 'warning' : 'neutral'">
                      {{ item.category }}
                    </ZBadge>
                  </div>
                </template>
              </ZList>
            </ZCard>

            <ZCard title="Studio Log Console (5,000+ entries)">
              <template #actions>
                <ZButton size="sm" icon="plus" @click="appendLogs">Append 100</ZButton>
              </template>
              <ZLogView :entries="logs" :height="220" @clear="logs = []" />
            </ZCard>

            <ZCard title="Sortable Virtual Table (1,000 rows)" subtitle="Drag column edges to resize; toggle visibility from Columns menu">
              <ZTable
                v-model:selected-key="tableSelected"
                :columns="tableColumns"
                :rows="tableRows"
                :height="220"
                resizable-columns
                column-toggle
              />
            </ZCard>

            <ZCard title="Virtualized 20,000-Asset Grid" subtitle="Constant DOM row window with zero per-card backdrop-filter; Ctrl/Shift multi-select">
              <template #actions>
                <ZBadge tone="info">{{ selectedGridKeys.length }} selected</ZBadge>
              </template>
              <ZVirtualGrid
                v-model:selected-key="selectedGridKey"
                v-model:selected-keys="selectedGridKeys"
                :items="allRows"
                :min-column-width="148"
                :item-height="112"
                :height="252"
                multiple
              >
                <template #item="{ item }">
                  <div class="demo-thumb">
                    <div
                      class="demo-thumb__art"
                      :style="{
                        background:
                          item.id % 4 === 0
                            ? 'linear-gradient(135deg, #355880, #6d9bc9)'
                            : item.id % 4 === 1
                              ? 'linear-gradient(135deg, #2e5d4f, #6fa88e)'
                              : item.id % 4 === 2
                                ? 'linear-gradient(135deg, #745b2c, #c9a563)'
                                : 'linear-gradient(135deg, #6e3942, #c4747c)',
                      }"
                    >
                      <span>{{ item.category.slice(0, 3).toUpperCase() }}</span>
                    </div>
                    <div class="demo-thumb__meta">{{ item.label }}</div>
                  </div>
                </template>
              </ZVirtualGrid>
            </ZCard>

            <ZCard title="Scene Hierarchy Tree">
              <ZSearchField v-model="treeFilter" placeholder="Filter tree…" />
              <ZTree
                v-model:selected-key="treeSelected"
                v-model:expanded-keys="treeExpanded"
                :nodes="treeNodes"
                :filter="treeFilter"
              />
            </ZCard>
          </div>

          <!-- NODE GRAPH -->
          <div v-else-if="page === 'graph'" key="graph" class="demo-stack">
            <ZCard
              title="Node Editor Visual Primitives"
              subtitle="Pure UI building blocks — workflow compilation, DCC IPC, and execution stay in host apps"
            >
              <template #actions>
                <ZButton size="sm" variant="ghost" :active="graphZoom === 0.75" @click="graphZoom = 0.75">75%</ZButton>
                <ZButton size="sm" variant="ghost" :active="graphZoom === 1" @click="graphZoom = 1">100%</ZButton>
                <ZButton size="sm" variant="ghost" :active="graphZoom === 1.25" @click="graphZoom = 1.25">125%</ZButton>
                <ZButton size="sm" icon="search" @click="pickerOpen = true">Add Node</ZButton>
                <ZButton size="sm" variant="ghost" @click="drillIntoSubgraph">Drill Down</ZButton>
              </template>
              <ZBreadcrumb :items="graphPath" :max-items="3" @select="onBreadcrumbSelect" />
              <ZContextMenu :items="contextItems" @select="onDemoContextSelect">
                <ZGraphCanvas
                  ref="graphCanvasRef"
                  v-model:x="graphPanX"
                  v-model:y="graphPanY"
                  v-model:zoom="graphZoom"
                  :height="430"
                  @pointerdown="onGraphStageDown"
                  @pointermove="onCanvasMove"
                  @pointerup="onCanvasUp"
                  @pointercancel="onCanvasUp"
                  @lostpointercapture="onCanvasUp"
                  @fit-request="fitGraphView"
                  @canvas-click="onCanvasClick"
                >
                  <ZGraphGroup
                    id="g-pre"
                    title="Pre-Process Stage"
                    tone="info"
                    :x="groupBox.x"
                    :y="groupBox.y"
                    :width="groupBox.width"
                    :height="groupBox.height"
                    :scale="graphZoom"
                    @move="onGroupMove"
                    @resize="onGroupResize"
                  />
                  <svg class="demo-canvas__svg zgy-gcanvas__svg">
                    <ZGraphEdge
                      v-for="edge in edgeCoords"
                      :key="edge.id"
                      :id="edge.id"
                      :x1="edge.x1"
                      :y1="edge.y1"
                      :x2="edge.x2"
                      :y2="edge.y2"
                      :active="edge.active"
                      :animated="edge.active"
                      :highlighted="hoveredPortNodeId === edge.from || hoveredPortNodeId === edge.to"
                      :label="edge.label"
                      arrow
                      deletable
                      :selected="selectedEdgeId === edge.id"
                      @select="selectedEdgeId = $event"
                      @delete="onDeleteEdge"
                    />
                    <ZGraphEdge
                      v-if="draftWire"
                      id="draft"
                      :x1="draftWire.x1"
                      :y1="draftWire.y1"
                      :x2="draftWire.x2"
                      :y2="draftWire.y2"
                      draft
                    />
                  </svg>
                  <ZGraphNode
                    v-for="node in graphNodes"
                    :key="node.id"
                    :id="node.id"
                    :title="node.title"
                    :subtitle="node.subtitle"
                    :x="node.x"
                    :y="node.y"
                    :scale="graphZoom"
                    :accent="node.accent"
                    :status="node.status"
                    :selected="selectedNodeIds.includes(node.id)"
                    collapsible
                    v-model:collapsed="node.collapsed"
                    @select="selectedNodeId = $event; selectedNodeIds = [$event]"
                    @drag="onNodeDrag"
                    @drag-end="onNodeDragEnd"
                  >
                    <template #inputs>
                      <ZGraphPort
                        id="in"
                        direction="input"
                        label="In"
                        type-label="any"
                        tone="data"
                        :multi="node.id === 'out'"
                        :compatible="Boolean(draftWire && draftWire.fromId !== node.id)"
                        :connected="node.id !== 'src'"
                        @connect-end="onWireEnd(node.id)"
                        @hover-start="hoveredPortNodeId = node.id"
                        @hover-end="hoveredPortNodeId = null"
                      />
                    </template>
                    <template #outputs>
                      <ZGraphPort
                        id="out"
                        direction="output"
                        label="Out"
                        tone="num"
                        :connected="node.id !== 'out'"
                        @connect-start="onWireStart(node.id, $event)"
                        @hover-start="hoveredPortNodeId = node.id"
                        @hover-end="hoveredPortNodeId = null"
                      />
                    </template>
                  </ZGraphNode>

                  <template #overlay>
                    <ZGraphMarquee
                      :active="marquee.active"
                      :x1="marquee.x1"
                      :y1="marquee.y1"
                      :x2="marquee.x2"
                      :y2="marquee.y2"
                    />
                    <ZGraphMinimap
                      :nodes="minimapNodes"
                      :viewport="minimapViewport"
                      @navigate="onMinimapNavigate"
                    />
                  </template>
                </ZGraphCanvas>
              </ZContextMenu>
            </ZCard>
          </div>
          </Transition>
        </main>
      </div>

      <ZStatusBar :status-text="`Theme: ${theme} · Quality: ${quality}`" tone="success">
        <template #center>
          <span>Press ⌘K / Ctrl+K for Command Palette</span>
        </template>
        <template #end>
          <span>Zgy UI Kit v{{ TOKENS_VERSION }}</span>
        </template>
      </ZStatusBar>
    </div>

    <ZDialog
      v-model:open="dialogOpen"
      title="Confirm Action"
      description="Teleported dialog inherits theme, quality tier, and motion preferences."
      confirm-label="Apply"
      cancel-label="Cancel"
      @confirm="dialogOpen = false; pushToast({ title: 'Confirmed', tone: 'success' })"
    >
      <p style="margin: 0; color: var(--zgy-muted)">
        Press <kbd>Escape</kbd> or click outside to close. Keyboard focus is trapped inside this modal.
      </p>
    </ZDialog>

    <ZDialog
      v-model:open="pickerOpen"
      title="Node Picker"
      description="Filterable visual command search palette"
      :show-footer="false"
      :width="460"
    >
      <ZCommandSearch :items="pickerItems" @select="addPickerNode" @escape="pickerOpen = false" />
    </ZDialog>

    <ZDrawer
      v-model:open="drawerOpen"
      title="Node & Window Details"
      description="Glass slide-over drawer sharing focus trap and LIFO Escape stack with ZDialog."
      placement="right"
      size="md"
      show-footer
    >
      <div class="demo-stack">
        <ZInspector title="Render Properties" badge="3">
          <ZPropertyRow label="Exposure" :modified="inspectorExposure !== 0" resettable @reset="inspectorExposure = 0">
            <ZNumberInput v-model="inspectorExposure" :step="0.1" label="EV" />
          </ZPropertyRow>
          <ZPropertyRow label="Gamma" :modified="inspectorGamma !== 2.2" resettable @reset="inspectorGamma = 2.2">
            <ZNumberInput v-model="inspectorGamma" :step="0.1" :min="0.5" :max="4" label="γ" />
          </ZPropertyRow>
        </ZInspector>
      </div>
      <template #footer>
        <ZButton variant="ghost" @click="drawerOpen = false">Close</ZButton>
        <ZButton variant="primary" @click="drawerOpen = false; pushToast({ title: 'Drawer saved', tone: 'success' })">Apply</ZButton>
      </template>
    </ZDrawer>

    <ZToastContainer />
  </ZThemeProvider>
</template>
