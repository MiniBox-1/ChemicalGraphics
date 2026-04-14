import json

from PySide6.QtWidgets import (QApplication,QMainWindow)
from cWidgets import *
import os
class mainStart(QApplication):
    @property
    def window(self):
        return self.__mainWindow
    def __init__(self,args=None,StartWindow=None,**kwargs):
        if args is None:
            args=[]
        super().__init__(args)
        if StartWindow is None:
            self.__mainWindow=QMainWindow()
        else:
            self.__mainWindow=StartWindow()
        self.__mainWindow.setWindowTitle(kwargs.get("title","药物关系图谱"))
        self.__mainWindow.setGeometry(*kwargs.get("rect",(200, 200, 1200, 800)))
    def __enter__(self,*args):
        return self
    def __exit__(self, exc_type, exc, tb):
        self.__mainWindow.show()
        self.exec()



if __name__=="__main__":
    
    with mainStart([],cMainWindow,rect=((252, 124, 1441, 800))) as app:
        app.window.load_state()