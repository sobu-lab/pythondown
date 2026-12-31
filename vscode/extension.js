const vscode = require("vscode");
const { execFile } = require("child_process");
const fs = require("fs");
const os = require("os");
const path = require("path");

function scriptPath(context) {
  const configured = vscode.workspace
    .getConfiguration("pythondown")
    .get("scriptPath");
  if (configured) return configured;
  return path.join(context.extensionPath, "..", "pythondown.py");
}

function render(context, document) {
  return new Promise((resolve, reject) => {
    const python = vscode.workspace
      .getConfiguration("pythondown")
      .get("pythonPath", "python3");
    const dir = document.isUntitled
      ? os.tmpdir()
      : path.dirname(document.uri.fsPath);
    const tmpMd = path.join(dir, ".pythondown-preview.md");
    const tmpHtml = path.join(dir, ".pythondown-preview.html");
    fs.writeFileSync(tmpMd, document.getText(), "utf8");
    execFile(
      python,
      [scriptPath(context), tmpMd, tmpHtml],
      { cwd: dir },
      (error, stdout, stderr) => {
        try { fs.unlinkSync(tmpMd); } catch {}
        if (error) {
          reject(new Error(stderr || error.message));
          return;
        }
        const html = fs.readFileSync(tmpHtml, "utf8");
        try { fs.unlinkSync(tmpHtml); } catch {}
        resolve(html);
      }
    );
  });
}

function activate(context) {
  let panel = null;

  const preview = vscode.commands.registerCommand(
    "pythondown.preview",
    async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return;
      try {
        const html = await render(context, editor.document);
        if (!panel) {
          panel = vscode.window.createWebviewPanel(
            "pythondownPreview",
            "Pythondown Preview",
            vscode.ViewColumn.Beside,
            {}
          );
          panel.onDidDispose(() => { panel = null; });
        }
        panel.webview.html = html;
        panel.reveal(vscode.ViewColumn.Beside);
      } catch (e) {
        vscode.window.showErrorMessage(`Pythondown: ${e.message}`);
      }
    }
  );

  const exportHtml = vscode.commands.registerCommand(
    "pythondown.exportHtml",
    async () => {
      const editor = vscode.window.activeTextEditor;
      if (!editor) return;
      try {
        const html = await render(context, editor.document);
        const target = await vscode.window.showSaveDialog({
          filters: { HTML: ["html"] },
          defaultUri: editor.document.isUntitled
            ? undefined
            : vscode.Uri.file(
                editor.document.uri.fsPath.replace(/\.[^.]+$/, ".html")
              ),
        });
        if (!target) return;
        fs.writeFileSync(target.fsPath, html, "utf8");
        vscode.window.showInformationMessage(
          `Pythondown: exported ${path.basename(target.fsPath)}`
        );
      } catch (e) {
        vscode.window.showErrorMessage(`Pythondown: ${e.message}`);
      }
    }
  );

  const onSave = vscode.workspace.onDidSaveTextDocument((doc) => {
    if (panel && doc.languageId === "markdown") {
      vscode.commands.executeCommand("pythondown.preview");
    }
  });

  context.subscriptions.push(preview, exportHtml, onSave);
}

function deactivate() {}

module.exports = { activate, deactivate };
