const { contextBridge, ipcRenderer } = require('electron');

contextBridge.exposeInMainWorld('spirit', {
  listTexts: () => ipcRenderer.invoke('corpus:list'),
  loadText: (id) => ipcRenderer.invoke('corpus:load', id),
});
