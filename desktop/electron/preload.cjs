const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('rpaLibrary', Object.freeze({
    boot: () => ipcRenderer.invoke('rpa:boot'),
    request: (op, args) => ipcRenderer.invoke('rpa:library', op, args),
    workspace: () => ipcRenderer.invoke('rpa:workspace'),
    saveDesktop: input => ipcRenderer.invoke('rpa:save-desktop', input),
    probeDesktop: () => ipcRenderer.invoke('rpa:probe-desktop'),
    openDesktop: (mode, password) => ipcRenderer.invoke('rpa:open-desktop', mode, password),
    copyLocalMcp: () => ipcRenderer.invoke('rpa:copy-local-mcp'),
    onViewerFinished: callback => {
        if (typeof callback === 'function') ipcRenderer.on('rpa:viewer-finished', (_event, result) => callback(result));
    },
    chooseFolder: () => ipcRenderer.invoke('rpa:folder'),
    chooseIcon: id => ipcRenderer.invoke('rpa:choose-icon', id),
    clearIcon: id => ipcRenderer.invoke('rpa:clear-icon', id),
}));
