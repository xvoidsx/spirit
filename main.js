const { app, BrowserWindow, ipcMain } = require('electron');
const fs = require('fs');
const path = require('path');

const CORPUS_DIR = path.join(__dirname, 'corpus');

function corpusFiles() {
  return fs.readdirSync(CORPUS_DIR).filter((f) => f.endsWith('.json'));
}

// Library index: metadata only, no book content.
ipcMain.handle('corpus:list', () => {
  const texts = corpusFiles().map((file) => {
    const data = JSON.parse(fs.readFileSync(path.join(CORPUS_DIR, file), 'utf8'));
    const { books, ...meta } = data;
    meta.bookCount = books.length;
    meta.chapterCount = books.reduce((n, b) => n + b.chapters.length, 0);
    return meta;
  });
  // Shelf order: Bibles first, then lost books and the Gnostic
  // shelf beside them, then the other traditions.
  const order = { Christianity: 0, 'Lost Books': 1, Gnostic: 2 };
  return texts.sort((a, b) =>
    (order[a.tradition] ?? 3) - (order[b.tradition] ?? 3) ||
    a.tradition.localeCompare(b.tradition) ||
    a.title.localeCompare(b.title));
});

// Full text of one work, by id.
ipcMain.handle('corpus:load', (_event, id) => {
  const file = corpusFiles().find((f) => f === `${id}.json`);
  if (!file) throw new Error(`unknown text: ${id}`);
  return JSON.parse(fs.readFileSync(path.join(CORPUS_DIR, file), 'utf8'));
});

function createWindow() {
  const win = new BrowserWindow({
    width: 1100,
    height: 800,
    backgroundColor: '#000000',
    title: 'spirit',
    autoHideMenuBar: true,
    webPreferences: {
      preload: path.join(__dirname, 'preload.js'),
      contextIsolation: true,
      nodeIntegration: false,
    },
  });
  win.loadFile(path.join(__dirname, 'src', 'index.html'));
}

app.whenReady().then(() => {
  createWindow();
  app.on('activate', () => {
    if (BrowserWindow.getAllWindows().length === 0) createWindow();
  });
});

app.on('window-all-closed', () => {
  if (process.platform !== 'darwin') app.quit();
});
