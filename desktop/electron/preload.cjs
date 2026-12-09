const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('rpaLibrary', Object.freeze({
    boot: () => ipcRenderer.invoke('rpa:boot'),
    request: (op, args) => ipcRenderer.invoke('rpa:library', op, args),
    workspace: () => ipcRenderer.invoke('rpa:workspace'),
    saveDesktop: (input, previous) => ipcRenderer.invoke('rpa:save-desktop', input, previous),
    chooseDesktop: (key, remove) => ipcRenderer.invoke('rpa:choose-desktop', key, remove),
    multiview: keys => ipcRenderer.invoke('rpa:multiview', keys),
    studio: (options,bounds) => ipcRenderer.invoke('rpa:studio',options,bounds),
    placeStudio: rect => ipcRenderer.invoke('rpa:studio-place',rect),
    closeStudio: () => ipcRenderer.invoke('rpa:studio-close'),
    onStudioClosed: callback => ipcRenderer.on('rpa:studio-closed',()=>callback()),
    managed: (op, engine) => ipcRenderer.invoke('rpa:managed', op, engine),
    http: (op, input) => ipcRenderer.invoke('rpa:http', op, input),
    archive: (op, id) => ipcRenderer.invoke('rpa:archive', op, id),
    importExample: () => ipcRenderer.invoke('rpa:import-example'),
    probeDesktop: () => ipcRenderer.invoke('rpa:probe-desktop'),
    openDesktop: (mode, password) => ipcRenderer.invoke('rpa:open-desktop', mode, password),
    copyLocalMcp: () => ipcRenderer.invoke('rpa:copy-local-mcp'),
    assignAgentVnc: input => ipcRenderer.invoke('rpa:assign-agent-vnc', input),
    onViewerFinished: callback => {
        if (typeof callback === 'function') ipcRenderer.on('rpa:viewer-finished', (_event, result) => callback(result));
    },
    chooseFolder: () => ipcRenderer.invoke('rpa:folder'),
    chooseIcon: id => ipcRenderer.invoke('rpa:choose-icon', id),
    clearIcon: id => ipcRenderer.invoke('rpa:clear-icon', id),
}));
