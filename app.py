import sys, os, subprocess, json
from PyQt6.QtWidgets import QApplication, QFileDialog
from PyQt6.QtWebEngineWidgets import QWebEngineView
from PyQt6.QtWebChannel import QWebChannel
from PyQt6.QtCore import QObject, pyqtSlot, QUrl
import requests

CLIENT_PROCESS = None

class Bridge(QObject):
    def __init__(self):
        super().__init__()
        self.selected_file = None
        self.selected_user = None
        self.client_running = False
        open("client.log","w").close()

    @pyqtSlot(result=str)
    def chooseFile(self):
        dialog = QFileDialog()
        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        if dialog.exec():
            files = dialog.selectedFiles()
            if files:
                self.selected_file = files[0]
                self.appendLog(f"Выбран файл: {os.path.basename(self.selected_file)}")
                return os.path.basename(self.selected_file)
        return ""

    @pyqtSlot(str)
    def setSelectedUser(self, username):
        self.selected_user = username
        self.appendLog(f"Выбран ПК: {username}")

    @pyqtSlot(result=str)
    def getSelectedFile(self):
        if self.selected_file:
            return os.path.basename(self.selected_file)
        return "Файл не выбран"

    @pyqtSlot()
    def sendFile(self):
        if not self.selected_file:
            self.appendLog("Файл не выбран!")
            return
        if not self.selected_user:
            self.appendLog("Не выбран ПК!")
            return
        try:
            cfg=json.load(open("config.json"))
            url=f"http://{cfg['server']}:{cfg['port']}/upload"
            with open(self.selected_file,"rb") as f:
                files={"file": f}
                r=requests.post(url, files=files)
                if r.status_code==200:
                    self.appendLog(f"Файл {os.path.basename(self.selected_file)} отправлен ПК: {self.selected_user}")
                else:
                    self.appendLog(f"Ошибка отправки файла: {r.status_code}")
        except Exception as e:
            self.appendLog(str(e))

    # Клиент
    @pyqtSlot()
    def startClient(self):
        global CLIENT_PROCESS
        if self.client_running:
            self.appendLog("Клиент уже запущен")
            return
        CLIENT_PROCESS = subprocess.Popen([sys.executable, "client.py"])
        self.client_running = True
        self.appendLog("Клиент запущен")

    @pyqtSlot()
    def stopClient(self):
        global CLIENT_PROCESS
        if CLIENT_PROCESS:
            CLIENT_PROCESS.terminate()
            CLIENT_PROCESS = None
            self.client_running = False
            self.appendLog("Клиент остановлен")
            if os.path.exists("users.json"): os.remove("users.json")

    # Автозагрузка
    @pyqtSlot()
    def enableAuto(self):
        os.system("python enable_autostart.py")
        self.appendLog("Автозагрузка включена")

    @pyqtSlot()
    def disableAuto(self):
        os.system("python disable_autostart.py")
        self.appendLog("Автозагрузка выключена")

    @pyqtSlot(str)
    def appendLog(self,text):
        with open("client.log","a") as f: f.write(text+"\n")

    @pyqtSlot(result=str)
    def getUsers(self):
        try:
            with open("users.json") as f: return f.read()
        except: return "[]"

    @pyqtSlot(result=str)
    def getLog(self):
        try:
            with open("client.log") as f: return f.read()
        except: return ""

# GUI
app = QApplication(sys.argv)
view = QWebEngineView()
view.resize(1000,700)

channel = QWebChannel()
bridge = Bridge()
channel.registerObject("bridge", bridge)
view.page().setWebChannel(channel)

ui = os.path.abspath("ui.html")
view.load(QUrl.fromLocalFile(ui))
view.show()

bridge.startClient()  # автозапуск клиента

sys.exit(app.exec())
