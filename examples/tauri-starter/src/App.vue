<script setup lang="ts">
import { ref } from "vue";
import "@zgy-ui/vue/styles.css";
import {
  ZButton,
  ZCard,
  ZContextMenu,
  ZDrawer,
  ZInspector,
  ZNumberInput,
  ZPropertyRow,
  ZSidebar,
  ZSwitch,
  ZThemeProvider,
  ZTitleBar,
  type ZMenuItem,
  type ZSidebarItem,
} from "@zgy-ui/vue";

const page = ref("scene");
const drawerOpen = ref(false);
const exposure = ref(0.5);
const autoSave = ref(true);

const navItems: ZSidebarItem[] = [
  { id: "scene", label: "Scene", icon: "layers" },
  { id: "settings", label: "Settings", icon: "sliders" },
];

const ctxItems: ZMenuItem[] = [
  { id: "inspect", label: "Open Inspector", icon: "sliders" },
  { id: "sep", separator: true },
  { id: "reset", label: "Reset Exposure", icon: "refresh" },
];

const onWindowAction = async (action: "minimize" | "maximize" | "close") => {
  try {
    const { getCurrentWindow } = await import("@tauri-apps/api/window");
    const win = getCurrentWindow();
    if (action === "minimize") await win.minimize();
    else if (action === "maximize") await win.toggleMaximize();
    else await win.close();
  } catch {
    // Running outside Tauri shell (browser preview).
  }
};

const onContextSelect = (item: ZMenuItem) => {
  if (item.id === "inspect") drawerOpen.value = true;
  if (item.id === "reset") exposure.value = 0;
};
</script>

<template>
  <ZThemeProvider theme="liquid-dark" follow-system ambient>
    <div style="display:flex;flex-direction:column;height:100vh;padding:10px;gap:10px;">
      <ZTitleBar
        title="Zgy Studio Starter"
        subtitle="Vue 3 + Tauri"
        @minimize="onWindowAction('minimize')"
        @maximize="onWindowAction('maximize')"
        @close="onWindowAction('close')"
      />
      <div style="display:flex;flex:1;min-height:0;gap:10px;">
        <ZSidebar v-model="page" :items="navItems" />
        <ZContextMenu :items="ctxItems" style="flex:1;min-width:0;" @select="onContextSelect">
          <ZCard title="Workspace" subtitle="Right-click anywhere for context menu">
            <ZInspector title="Viewport" badge="2">
              <ZPropertyRow
                label="Exposure"
                :modified="exposure !== 0"
                resettable
                @reset="exposure = 0"
              >
                <ZNumberInput v-model="exposure" :step="0.1" label="EV" />
              </ZPropertyRow>
              <ZPropertyRow label="Auto-Save">
                <ZSwitch v-model="autoSave" label="Enabled" />
              </ZPropertyRow>
            </ZInspector>
            <div style="margin-top:12px;">
              <ZButton variant="primary" @click="drawerOpen = true">Open Details Drawer</ZButton>
            </div>
          </ZCard>
        </ZContextMenu>
      </div>
    </div>
    <ZDrawer v-model:open="drawerOpen" title="Item Details" placement="right" size="md">
      <p style="margin:0;color:var(--zgy-muted);">Frameless Tauri + Zgy UI Kit starter drawer.</p>
    </ZDrawer>
  </ZThemeProvider>
</template>
