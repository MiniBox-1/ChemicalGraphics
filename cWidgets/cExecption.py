from PySide6.QtWidgets import QMessageBox


class LackOfRError(Exception):
    def __init__(self,msg):
        super().__init__(msg)
class EmptyPaddingError(Exception):
    def __init__(self,msg):
        super().__init__(msg)
class UncertainDockError(Exception):
    def __init__(self,msg):
        super().__init__(msg)

class Smiles2MolError(Exception):
    def __init__(self,name):
        super().__init__(f"Can't convert {name} to mol")




class Log:
    Buffer=None
    def Warning(msg:str):
        if Log.Buffer is not None and Log.Buffer!=msg:
            QMessageBox.warning(
                None,
                "Warning",
                msg,
                QMessageBox.StandardButton.Ok ,  
                QMessageBox.StandardButton.Ok
            )
            Log.Buffer=msg

        