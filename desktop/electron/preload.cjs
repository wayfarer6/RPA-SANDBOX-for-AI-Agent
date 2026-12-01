const { contextBridge, ipcRenderer } = require('electron');
contextBridge.exposeInMainWorld('rpaLibrary', Object.freeze({
    boot: () => ipcRenderer.invoke('rpa:boot'),
    request: (op, args) => ipcRenderer.invoke('rpa:library', op, args),
    chooseFolder: () => ipcRenderer.invoke('rpa:folder'),
    chooseIcon: id => ipcRenderer.invoke('rpa:choose-icon', id),
    clearIcon: id => ipcRenderer.invoke('rpa:clear-icon', id),
}));
