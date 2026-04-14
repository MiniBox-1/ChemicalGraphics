

import json

from PySide6.QtWidgets import QApplication, QCheckBox,QDialog, QDialogButtonBox, QFormLayout, QHBoxLayout, QHeaderView, QLabel, QLineEdit, QMainWindow, QMenu, QMessageBox, QPushButton, QSizePolicy, QSpinBox, QStyle, QTableWidget, QTableWidgetItem, QTextEdit, QVBoxLayout, QWidget
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import  QColor, QPixmap, QAction
from .ChemSupport import ChemOperator
SEPARATOR = ";!@!;"


class PropertyTableDialog(QDialog):

    def __init__(self, node, parent=None):
        super().__init__(parent)
        self.node = node
        self.dirty = False
        self.setWindowTitle("节点属性")
        self.resize(500, 400)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(5, 5, 5, 5)
        layout.setSpacing(5)

        # 表格
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["属性名", "属性值"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        layout.addWidget(self.table, 1)

        # 加减按钮容器
        btn_container = QWidget()
        btn_layout = QHBoxLayout(btn_container)
        btn_layout.setContentsMargins(0, 0, 0, 0)
        btn_layout.setSpacing(5)

        add_btn = QPushButton("+")
        add_btn.setFixedSize(30, 30)
        add_btn.setToolTip("增加行")
        add_btn.clicked.connect(self.add_row)
        btn_layout.addWidget(add_btn)

        remove_btn = QPushButton("-")
        remove_btn.setFixedSize(30, 30)
        remove_btn.setToolTip("删除行")
        remove_btn.clicked.connect(self.remove_row)
        btn_layout.addWidget(remove_btn)

        # 手动创建确定/取消按钮，顺序：取消在左，确定在右
        cancel_btn = QPushButton("取消")
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)

        button_widget = QWidget()
        button_layout = QHBoxLayout(button_widget)
        button_layout.setContentsMargins(0, 0, 0, 0)
        button_layout.addWidget(cancel_btn)   # 取消在左
        button_layout.addWidget(ok_btn)       # 确定在右

        # 底部行：左侧加减，中间伸缩，右侧按钮
        bottom_layout = QHBoxLayout()
        bottom_layout.addWidget(btn_container)
        bottom_layout.addStretch()
        bottom_layout.addWidget(button_widget)
        layout.addLayout(bottom_layout)

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)

        

        self.load_data()          # 加载数据，此时尚未连接 itemChanged 信号，不会误触发 dirty
        if self.table.rowCount() == 0:
            self.add_row()         # 添加默认空行

        self.table.itemChanged.connect(self.setDirty)   # 连接信号，用户修改单元格时标记 dirty
        self.dirty=False
    def load_data(self):
        """从 node.data 加载数据，遇到包含分隔符的值自动拆分为多行"""
        for key, value in self.node.data.items():
            # 如果值为空字符串，则显示一行空值；否则按分隔符拆分
            values = value.split(SEPARATOR) if value else [""]
            for v in values:
                row = self.table.rowCount()
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem(str(key)))
                self.table.setItem(row, 1, QTableWidgetItem(str(v)))
    def add_row(self):
        """添加一行空数据"""
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(""))
        self.table.setItem(row, 1, QTableWidgetItem(""))
        self.setDirty()
    def remove_row(self):
        """删除当前选中的行"""
        current_row = self.table.currentRow()
        if current_row >= 0:
            self.table.removeRow(current_row)
        self.setDirty()
    def accept(self):
        try:
            """保存数据：将相同键的多行用分隔符合并为一个值"""
            self.table.setCurrentItem(None)
            new_data = {}
            for row in range(self.table.rowCount()):
                key_item = self.table.item(row, 0)
                value_item = self.table.item(row, 1)
                if key_item and key_item.text().strip():
                    key = key_item.text().strip()
                    value = value_item.text().strip() if value_item else ""
                    if key in new_data:
                        # 键已存在，用分隔符拼接
                        new_data[key] += SEPARATOR + value
                    else:
                        new_data[key] = value
            self.node.data = new_data
            super().accept()
        except Exception as e:
            print(e)
            super().accept()
    def reject(self):
        try:
            self.table.setCurrentItem(None)
            if self.dirty:
                reply = QMessageBox.question(
                    self,
                    "确认放弃更改",
                    "确定要放弃所有更改退出？选No返回",
                    QMessageBox.Yes | QMessageBox.No,
                    QMessageBox.No
                )
                if reply == QMessageBox.Yes:
                    super().reject()
            else:
                super().reject()
        except Exception as e:
            print(e)
            super().reject()
    def setDirty(self):
        self.dirty = True
    def PasteContext(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if not text:
            return
        try:
            data=json.loads(text)
        except json.JSONDecodeError:
            return 
        if 'keys' in data and 'values' in data:
            row_count=self.table.rowCount()
            now=row_count+len(data["values"])
            self.table.setRowCount(now)
            for index,pack in enumerate(zip(data["keys"],data["values"]),start=row_count):
                key,value=pack
                if (item:=self.table.item(index,0)) is None:
                    self.table.setItem(index,0,QTableWidgetItem(key))
                else:
                    item.setText(key)
                
                if (item:=self.table.item(index,1)) is None:
                    self.table.setItem(index,1,QTableWidgetItem(value))
                else:
                    item.setText(value)
    def GetModel(self):
        clipboard = QApplication.clipboard()
        clipboard.setText("""
将下面数据以键值对数组的方式写成Josn格式，以keys和values的索引配对
要求keys为数据内容如'IC50'，'Ki'等
values中包括数据的范围，单位，背景条件，(数值)[(单位)|(条件)]如在EGFR，enz assays中测试的结果为50μM，则填写为50[μM|EGFR，enz assays]，不加标准差
{
'keys':[],
'values':[]             
}
如{
'keys':['IC50','IC50,'Ki',],
'values':['10.8[nM|WG1023,EGFR, enz assays]','0.98[nM|WG1024,VGFR, enz assays]','0.2[nM|EGFR, enz assays]']             
}
一个key只对一个value,keys只写种类(如'IC50','Ki')，不加任何注释，其余注释全部写到value条件中
""")
    def show_context_menu(self,pos):
        menu = QMenu(self)
        action_copy = QAction("粘贴", self)
        action_copy.triggered.connect(self.PasteContext)
        menu.addAction(action_copy)


        action_paste = QAction("获得模版", self)
        action_paste.triggered.connect(self.GetModel)
        menu.addAction(action_paste)
        menu.exec_(self.table.viewport().mapToGlobal(pos))

class NodeBaseDialog(QDialog):
    def __init__(self, name="", smiles="", comment="", src='', parent=None):
        super().__init__(parent)
        self.setWindowTitle("节点属性")
        self.setMinimumSize(450, 350)

        self.name_edit = QLineEdit(name)
        self.formula_edit = QLineEdit(smiles)
        self.src_edit = QLineEdit(src)
        self.comment_edit = QTextEdit(plainText=comment)

        self.comment_edit.setAcceptRichText(False)
        # self.comment_edit.setPlainText(comment)#强制声明
        self.name_edit.setFixedHeight(30)
        self.formula_edit.setFixedHeight(30)
        self.src_edit.setFixedHeight(30)

        form_layout = QFormLayout()
        form_layout.addRow("名字:", self.name_edit)
        form_layout.addRow("化学式:", self.formula_edit)
        form_layout.addRow("来源:", self.src_edit)
        form_layout.addRow("注释:", self.comment_edit)

        # --- 手动创建确定/取消按钮，右对齐，顺序：取消在左，确定在右 ---
        cancel_btn = QPushButton("取消")
        ok_btn = QPushButton("确定")
        ok_btn.clicked.connect(self.accept)
        cancel_btn.clicked.connect(self.reject)

        button_layout = QHBoxLayout()
        button_layout.addStretch()               # 将按钮推到右侧
        button_layout.addWidget(cancel_btn)      # 取消在左
        button_layout.addWidget(ok_btn)          # 确定在右
        # --- 结束 ---

        main_layout = QVBoxLayout(self)
        main_layout.addLayout(form_layout)
        main_layout.addLayout(button_layout)

        self.dirty=False
        self.name_edit.textChanged.connect(self.setDirty)
        self.formula_edit.textChanged.connect(self.setDirty)
        self.src_edit.textChanged.connect(self.setDirty)
        self.comment_edit.textChanged.connect(self.setDirty)

        self.resize(800, 600)

    def reject(self):
        if self.dirty:
            reply = QMessageBox.question(
                self,
                "确认放弃更改",
                "确定要放弃所有更改退出？选No返回",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                super().reject()
        else:
            super().reject()
    def setDirty(self):
        self.dirty=True

    @property
    def id(self):
        return self.name_edit.text()

    @property
    def smiles(self):
        return self.formula_edit.text()

    @property
    def comment(self):
        return self.comment_edit.toPlainText()

    @property
    def src(self):
        return self.src_edit.text()
class GlobalDataDialog(QDialog):
    # 分隔符常量，便于统一修改

    def __init__(self, parent):
        super().__init__(parent)
        self.setWindowTitle("全局数据")
        self.resize(600, 500)

        # 主布局
        layout = QVBoxLayout(self)

        # 表格：键值对编辑
        self.table = QTableWidget(0, 2)
        self.table.setHorizontalHeaderLabels(["属性名", "属性值"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        layout.addWidget(self.table)

        # 加减按钮行（靠左）
        btn_container = QWidget()
        btn_layout = QHBoxLayout(btn_container)
        btn_layout.setContentsMargins(0, 0, 0, 0)

        add_btn = QPushButton("+")
        add_btn.setFixedSize(30, 30)
        add_btn.setToolTip("增加行")
        add_btn.clicked.connect(self.add_row)
        btn_layout.addWidget(add_btn)

        remove_btn = QPushButton("-")
        remove_btn.setFixedSize(30, 30)
        remove_btn.setToolTip("删除行")
        remove_btn.clicked.connect(self.remove_row)
        btn_layout.addWidget(remove_btn)

        btn_layout.addStretch()  # 保持按钮靠左
        layout.addWidget(btn_container)

        # 注释编辑框
        self.comment_edit = QTextEdit()
        self.comment_edit.setPlaceholderText("输入注释...")
        self.comment_edit.setMinimumHeight(120)
        layout.addWidget(self.comment_edit)

        # 底部按钮
        cancel_btn = QPushButton("取消")
        ok_btn = QPushButton("确定")
        cancel_btn.clicked.connect(self.reject)
        ok_btn.clicked.connect(self.accept)

        button_layout = QHBoxLayout()
        button_layout.addStretch()
        button_layout.addWidget(cancel_btn)
        button_layout.addWidget(ok_btn)
        layout.addLayout(button_layout)

        # 加载初始数据
        self.load_data()

        # 若表格为空则添加一行
        if self.table.rowCount() == 0:
            self.add_row()

        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)
 
        self.dirty = False
        self.table.itemChanged.connect(self.setDirty)
        self.comment_edit.textChanged.connect(self.setDirty)
    def show_context_menu(self,pos):
        menu = QMenu(self)
        action_paste = QAction("复制", self)
        action_paste.triggered.connect(self.CopyContext)
        menu.addAction(action_paste)
        menu.exec_(self.table.viewport().mapToGlobal(pos))

    def load_data(self):
        for key, value in self.parent().dataDict.items():
            # 按分隔符拆分值，如果值为空字符串，split 返回 ['']，仍会插入一行空值
            values = value.split(SEPARATOR) if value else [""]
            for v in values:
                row = self.table.rowCount()
                self.table.insertRow(row)
                self.table.setItem(row, 0, QTableWidgetItem(str(key)))
                self.table.setItem(row, 1, QTableWidgetItem(str(v)))

        self.comment_edit.setPlainText(self.parent().comment)

    def add_row(self):
        """添加一行空数据"""
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(""))
        self.table.setItem(row, 1, QTableWidgetItem(""))
        self.setDirty()  # 用户添加行，标记已修改

    def remove_row(self):
        """删除当前选中的行"""
        current_row = self.table.currentRow()
        if current_row >= 0:
            self.table.removeRow(current_row)
        self.setDirty()

    def accept(self):
        """保存数据：合并相同键的值后存入父窗口"""
        new_dict = {}
        self.table.setCurrentItem(None)
        for row in range(self.table.rowCount()):
            key_item = self.table.item(row, 0)
            value_item = self.table.item(row, 1)
            if key_item and key_item.text().strip():
                key = key_item.text().strip()
                value = value_item.text().strip() if value_item else ""
                if key in new_dict:
                    # 键已存在，用分隔符拼接值
                    new_dict[key] += SEPARATOR + value
                else:
                    new_dict[key] = value
        self.parent().dataDict = new_dict
        self.parent().comment = self.comment_edit.toPlainText()
        super().accept()

    def reject(self):
        self.table.setCurrentItem(None)
        if self.dirty:
            reply = QMessageBox.question(
                self,
                "确认放弃更改",
                "确定要放弃所有更改退出？选No返回",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )
            if reply == QMessageBox.Yes:
                super().reject()
        else:
            super().reject()

    def keyPressEvent(self, event):
        if event.key() == Qt.Key_S and event.modifiers() == Qt.ControlModifier:
            self.accept()
        else:
            super().keyPressEvent(event)

    def setDirty(self):
        self.dirty = True
    def CopyContext(self):
        clipboard = QApplication.clipboard()
        data={}
        for index in range(self.table.rowCount()):
            data[self.table.item(index,0).text()]=self.table.item(index,1).text()
        clipboard.setText(json.dumps(data))
class TableSettingsDialog(QDialog):
    def __init__(self, parent=None, allow_auto=True):
        super().__init__(parent)
        self.setWindowTitle("表格设置")
        self.resize(900, 400)

        # ---------- 左侧表格（用于输入列标题）----------
        self.header_table = QTableWidget(1, 1)
        self.header_table.horizontalHeader().setDefaultSectionSize(120)
        self.header_table.horizontalHeader().setSectionResizeMode(QHeaderView.Fixed)
        self.header_table.verticalHeader().setVisible(False)
        self.header_table.horizontalHeader().setVisible(True)
        self.header_table.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.header_table.setItem(0, 0, QTableWidgetItem(""))
        self.header_table.item(0, 0).setTextAlignment(Qt.AlignCenter)

        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setSpacing(15)

        # ---------- 控件定义（按显示顺序）----------
        self.auto = QCheckBox("自动检测化合物可取代项")

        # 行数控件（化合物数量）
        self.spin_gap_rows = QSpinBox()
        self.spin_gap_rows.setRange(1, 1000)
        self.spin_gap_rows.setValue(3)

        # 子结构列数控件
        self.sub_structure_header = QLabel("子结构列数:")
        self.spin_gap_columns = QSpinBox()
        self.spin_gap_columns.setRange(1, 100)
        self.spin_gap_columns.setValue(1)

        # X取代基行数控件（新增）
        self.x_rows_header = QLabel("X取代基行数:")
        self.spin_x_rows = QSpinBox()
        self.spin_x_rows.setRange(0, 100)      # 可根据实际需求调整范围
        self.spin_x_rows.setValue(0)

        # ---------- 布局添加控件 ----------
        right_layout.addWidget(self.auto)

        right_layout.addWidget(QLabel("行数(化合物数):"))
        right_layout.addWidget(self.spin_gap_rows)

        # 子结构列数部分
        right_layout.addWidget(self.sub_structure_header)
        right_layout.addWidget(self.spin_gap_columns)

        # X取代基行数部分
        right_layout.addWidget(self.x_rows_header)
        right_layout.addWidget(self.spin_x_rows)

        # 列标题控制按钮
        right_layout.addWidget(QLabel("修改项目数:"))
        btn_manual_layout = QHBoxLayout()
        self.btn_add_col = QPushButton("添加空项")
        self.btn_del_col = QPushButton("删除空项")
        btn_manual_layout.addWidget(self.btn_add_col)
        btn_manual_layout.addWidget(self.btn_del_col)
        right_layout.addLayout(btn_manual_layout)

        # 批量添加列控件
        right_layout.addWidget(QLabel("批量添加空项"))
        batch_layout = QHBoxLayout()
        self.spin_batch_count = QSpinBox()
        self.spin_batch_count.setRange(1, 100)
        self.spin_batch_count.setValue(1)
        batch_layout.addWidget(self.spin_batch_count)
        self.btn_batch_add = QPushButton("批量添加空项(左边调整添加条数)")
        batch_layout.addWidget(self.btn_batch_add)
        right_layout.addLayout(batch_layout)

        # 删除所有空列按钮
        self.btn_remove_empty = QPushButton("删除所有空项")
        right_layout.addWidget(self.btn_remove_empty)

        right_layout.addStretch()

        # 确定/取消按钮
        button_layout = QHBoxLayout()
        self.btn_ok = QPushButton("确定")
        self.btn_cancel = QPushButton("取消")
        button_layout.addWidget(self.btn_ok)
        button_layout.addWidget(self.btn_cancel)
        right_layout.addLayout(button_layout)

        # 信号连接
        self.btn_add_col.clicked.connect(self.add_column)
        self.btn_del_col.clicked.connect(self.remove_column)
        self.btn_batch_add.clicked.connect(self.batch_add_columns)
        self.btn_remove_empty.clicked.connect(self.remove_empty_columns)
        self.btn_ok.clicked.connect(self.accept)
        self.btn_cancel.clicked.connect(self.reject)

        # 根据 allow_auto 设置 auto 复选框及相关控件的初始可见性
        if allow_auto:
            self.auto.toggled.connect(self._on_auto_toggled)  # 连接信号
            self.auto.setChecked(True)                        # 默认勾选，隐藏子控件
        else:
            self.auto.setChecked(False)
            self.auto.hide()                                   # 隐藏复选框
            # 强制显示子结构列数和X行数控件
            self.sub_structure_header.show()
            self.spin_gap_columns.show()
            self.x_rows_header.show()
            self.spin_x_rows.show()

        # 主布局
        main_layout = QHBoxLayout(self)
        main_layout.addWidget(self.header_table, 3)
        main_layout.addWidget(right_widget, 1)

        # 初始更新行高
        self.update_row_height()

        self.header_table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.header_table.customContextMenuRequested.connect(self.show_context_menu)

        self.allow_auto=allow_auto
    def _on_auto_toggled(self, checked):
        """自动检测复选框状态变化时，控制子结构列数和X取代基行数控件的显示/隐藏"""
        self.sub_structure_header.setVisible(not checked)
        self.spin_gap_columns.setVisible(not checked)
        self.x_rows_header.setVisible(not checked)
        self.spin_x_rows.setVisible(not checked)

        self.auto_get=checked

    def show_context_menu(self, pos):
        menu = QMenu(self)
        action_paste = QAction("粘贴", self)
        action_paste.triggered.connect(self.PasteContext)
        menu.addAction(action_paste)
        menu.exec_(self.header_table.viewport().mapToGlobal(pos))

    def update_row_height(self):
        viewport_height = self.header_table.viewport().height()
        header_height = self.header_table.horizontalHeader().height()
        new_height = viewport_height - header_height
        if new_height > 0:
            self.header_table.verticalHeader().setDefaultSectionSize(new_height)
            self.header_table.verticalHeader().updateGeometry()

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_row_height()

    def showEvent(self, event):
        super().showEvent(event)
        self.update_row_height()

    def add_column(self):
        col_count = self.header_table.columnCount()
        self.header_table.insertColumn(col_count)
        item = QTableWidgetItem('')
        item.setTextAlignment(Qt.AlignCenter)
        self.header_table.setItem(0, col_count, item)

    def remove_column(self):
        if self.header_table.columnCount() > 1:
            self.header_table.removeColumn(self.header_table.columnCount() - 1)

    def batch_add_columns(self):
        count = self.spin_batch_count.value()
        for _ in range(count):
            col = self.header_table.columnCount()
            self.header_table.insertColumn(col)
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignCenter)
            self.header_table.setItem(0, col, item)

    def remove_empty_columns(self):
        cols = self.header_table.columnCount()
        for col in range(cols - 1, -1, -1):
            item = self.header_table.item(0, col)
            if not item or not item.text().strip():
                self.header_table.removeColumn(col)
        if self.header_table.columnCount() == 0:
            self.header_table.insertColumn(0)
            item = QTableWidgetItem("")
            item.setTextAlignment(Qt.AlignCenter)
            self.header_table.setItem(0, 0, item)

    def closeEvent(self, arg__1):
        try:
            self.header_table.setCurrentItem(None)
        except Exception as e:
            print(e)
        return super().closeEvent(arg__1)

    @property
    def setting(self):
        """返回设置字典，仅包含当前可见控件的值"""
        headers = []
        for col in range(self.header_table.columnCount()):
            item = self.header_table.item(0, col)
            text = item.text() if item else ""
            headers.append(text)

        settings = {"headers": headers}

        # gap_rows 始终存在
        settings["gap_rows"] = self.spin_gap_rows.value()

        # 根据控件可见性添加可选字段
        if not self.allow_auto or not self.auto.isChecked():
            settings["gap_columns"] = self.spin_gap_columns.value()
            settings["x_rows"] = self.spin_x_rows.value()
        settings["Auto"] = self.auto.isChecked()

        return settings

    def PasteContext(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if not text:
            return
        try:
            data = json.loads(text)
        except:
            return None
        if "header" in data and "Compound_Line" in data:
            self.header_table.setColumnCount(len(data["header"]) - data["Compound_Line"])
            for index, title in enumerate(data["header"]):
                if index < data["Compound_Line"]:
                    continue
                item = self.header_table.item(0, index - data["Compound_Line"])
                if item is not None:
                    item.setText(title)
                else:
                    t = QTableWidgetItem(title)
                    self.header_table.setItem(0, index - data["Compound_Line"], t)
        if "context" in data:
            self.spin_gap_rows.setValue(len(data["context"]))
class ImageTextTableDialog(QDialog):
    BackgoundColor=(0, 255, 128)
    
    def __init__(self, rows: int, headers: list,parent=None,**kwargs):
        super().__init__(parent)
        self.setWindowTitle("数据表")
        self.resize(1000, 800)
        self.row = rows
        self.text_headers = headers
        self.Complete=set()

        if (smiles:=kwargs.get("smiles",None)) is not None:
            left_headers=ChemOperator.Count(smiles)
            self.compound_line=len(left_headers)
            self.parent_structure=smiles
            # self.mapping=data
        else:
            x_len=kwargs.get('x_len',0)
            r_len=kwargs.get('r_len',0)
            self.compound_line = x_len+r_len
            left_headers = (["R"] if r_len == 1 else [f"R{i+1}" for i in range(r_len)])+(["X"] if x_len == 1 else [f"X{i+1}" for i in range(x_len)])
        # 合并后的表头
        self.combined_header = left_headers + headers

        # 整个表格的缓存（QTableWidgetItem 对象）
        self.cache = []          # 二维列表，存储所有单元格的 item
        # 字符串数据（关闭窗口时从表格读取，显示时重建缓存）
        self.string_data = None  # 二维字符串列表，与 combined_header 对应

        # 创建主布局
        main_layout = QHBoxLayout(self)

        # 单个表格，包含左右所有列
        self.table = QTableWidget(rows, len(self.combined_header), self)
        self.table.setHorizontalHeaderLabels(self.combined_header)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        self.table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeToContents)
        # 右键菜单策略：连接到统一处理函数
        self.table.setContextMenuPolicy(Qt.CustomContextMenu)
        self.table.customContextMenuRequested.connect(self.show_context_menu)

        main_layout.addWidget(self.table)

        # 初始化数据（空数据）
        self._init_table_data(rows, len(self.combined_header))
        self.loadCache()

        self.isShowingPicture = False
        # self.parent_structure = None
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
    # ---------- 内部数据管理 ----------
    def _init_table_data(self, rows: int, cols: int, data=None):
        """
        初始化/更新整个表格的缓存。
        - 优先复用表格中已有的 QTableWidgetItem
        - 如果提供了 data（二维字符串列表），则用其填充；否则全部置空
        """
        self.table.setRowCount(rows)
        self.table.setColumnCount(cols)

        if data is not None:
            # 确保 data 行列数匹配
            assert len(data) == rows and all(len(row) == cols for row in data)
            self.cache = []
            for r in range(rows):
                row_cache = []
                for c in range(cols):
                    item = self.table.item(r, c)
                    if item is None:
                        item = QTableWidgetItem(data[r][c])
                    else:
                        item.setText(data[r][c])
                    row_cache.append(item)
                self.cache.append(row_cache)
            # 更新字符串数据（用于后续重建缓存）
            self.string_data = [list(row) for row in data]  # 转为可变列表方便修改
        else:
            # 空数据：全部填充空白字符串
            self.cache = []
            for r in range(rows):
                row_cache = []
                for c in range(cols):
                    item = self.table.item(r, c)
                    if item is None:
                        item = QTableWidgetItem("")
                    else:
                        item.setText("")
                    row_cache.append(item)
                self.cache.append(row_cache)
            self.string_data = [[""] * cols for _ in range(rows)]

    def setCache2Data(self):
        """从表格读取所有文本，如果正在展示文本则不保存,存入 string_data"""
        if self.isShowingPicture:#展示图片时不允许保存
            return
        rows = self.row
        cols = len(self.combined_header)
        data = []
        for r in range(rows):
            row_data = []
            for c in range(cols):
                item = self.table.item(r, c)
                row_data.append(item.text() if item is not None else '')
            data.append(row_data)
        self.string_data = data

    def generateCacheFromData(self):
        """从 string_data 重建缓存（复用已有 item）"""
        if self.string_data is None:
            return
        rows = self.row
        cols = len(self.combined_header)
        self.table.setRowCount(rows)
        self.table.setColumnCount(cols)

        self.cache = []
        for r in range(rows):
            row_cache = []
            for c in range(cols):
                item = self.table.item(r, c)
                if item is None:
                    item = QTableWidgetItem(self.string_data[r][c])
                else:
                    item.setText(self.string_data[r][c])
                row_cache.append(item)
            self.cache.append(row_cache)
        
    def loadCache(self):
        """将缓存中的内容加载到表格"""
        self.table.setRowCount(self.row)
        self.table.setColumnCount(len(self.combined_header))
        for r in range(self.row):
            for c in range(len(self.combined_header)):
                cached_item = self.cache[r][c]
                current_item = self.table.item(r, c)
                if current_item is not cached_item:
                    self.table.setItem(r, c, cached_item)
                # 若相同，则无需操作
        for row_single in self.Complete:
            item=self.table.item(row_single,0)
            if self.compound_line!=1:
                self.table.setSpan(row_single, 0, 1, self.compound_line)
            item.setBackground(QColor(0, 255, 128))

    # ---------- 右键菜单 ----------
    def show_context_menu(self, pos: QPoint):
        """根据点击的列索引显示不同菜单"""
        menu = QMenu(self)
        if not self.isShowingPicture:
            action_combine = QAction("转换为图片(合并至母结构)", self)
            action_combine.triggered.connect(self.Smiles2Structure)
            action_sep = QAction("转换为图片(无拼接，仅转换)", self)
            action_sep.triggered.connect(self.Smiles2StructureSeparately)
            action_text_save = QAction("强制保存", self)
            action_text_save.triggered.connect(self.setCache2Data)
            action_copy = QAction("复制", self)
            action_copy.triggered.connect(self.CopyContext)
            menu.addAction(action_copy)

            action_pa = QAction("粘贴", self)
            action_pa.triggered.connect(self.PasteContext)
            menu.addAction(action_pa)

            action_get_model = QAction("复制模版", self)
            action_get_model.triggered.connect(self.GetModel)
            menu.addAction(action_get_model)

            menu.addAction(action_text_save)
            menu.addAction(action_combine)
            menu.addAction(action_sep)

            action_combine=QAction("选择行为完整结构",self)
            action_combine.triggered.connect(self.combineWidget)
            menu.addAction(action_combine)


            action_reduce_sub=QAction("还原为记录子图",self)
            action_reduce_sub.triggered.connect(self.splitWidget)
            menu.addAction(action_reduce_sub)
        else:
            action_text = QAction("转换为文字", self)
            action_text.triggered.connect(self.Structure2Smiles)
            menu.addAction(action_text)
        
        menu.exec_(self.table.viewport().mapToGlobal(pos))
        # 右侧列无菜单，可忽略

    # ---------- 序列化 / 反序列化 ----------
    def Serialize(self):
        if self.isVisible():
            return None
        # 合并后的数据已存储在 string_data 中，直接返回
        return {
            "header": self.combined_header,
            "Context": self.string_data,
            "Compound_Line": self.compound_line,
            "Complete":list(self.Complete)
        }

    def Deserialize(self, data):
        if "header" not in data or "Compound_Line" not in data or "Context" not in data:
            return
        self.combined_header = data["header"]
        self.compound_line = data["Compound_Line"]
        self.text_headers = self.combined_header[self.compound_line:]  # 更新右侧表头（仅用于外部访问）

        self.Complete=set(data.get("Complete",set()))
        rows = len(data["Context"])
        cols = len(self.combined_header)
        self.row = rows

        # 直接使用传入的二维数据初始化
        self._init_table_data(rows, cols, data=data["Context"])
        self.loadCache()

    # ---------- 窗口事件 ----------
    def showEvent(self, arg__1):
        # 确保表头正确
        self.isShowingPicture=False
        self.table.setHorizontalHeaderLabels(self.combined_header)
        self.table.verticalHeader().setDefaultAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        # 从字符串数据重建缓存并加载
        self.generateCacheFromData()
        self.loadCache()
        super().showEvent(arg__1)

    def closeEvent(self, arg__1):
        try:
            # 强制结束编辑，提交数据
            self.table.setCurrentItem(None)
            self.setCache2Data()
            self.cache = None
            self.table.clear()
            for row in range(self.row):
                for index in range(self.compound_line):
                    if self.table.cellWidget(row,index) is not None:
                        self.table.setCellWidget(row,index,None)
        except Exception as e:
            print(e)
        super().closeEvent(arg__1)

    def Smiles2Structure(self):
        self.isShowingPicture=True
        self.setCache2Data()#绘图之前先保存一下文本
        if self.compound_line>1:
            for row in range(self.table.rowCount()):
                if row not in self.Complete:
                    frags = [(self.table.item(row, col).text() if self.table.item(row, col) is not None else "") for col in range(self.compound_line)]
                    pic=ChemOperator.Combine(self.parent_structure,
                                        self.combined_header[:self.compound_line:],
                                        *frags,
                                        output=QPixmap,
                                        Size=ChemOperator.Normal_In_Table)
                    if self.table.item(row,0) is not None:
                        self.table.item(row,0).setText("")
                    if pic is None:
                        continue
                    lab=QLabel()
                    lab.setPixmap(pic)
                    lab.setAlignment(Qt.AlignCenter)
                    
                    self.table.setCellWidget(row,0,lab)
                    self.table.resizeRowToContents(row)

                else:
                    self.table.clearSpans()
                    frag = self.table.item(row,0).text() if self.table.item(row, 0) is not None else ""
                    if not frag:
                        continue
                    pic=ChemOperator.ShowNormalStructure(frag,size=ChemOperator.Normal_In_Table,out=True)

                    lab=QLabel()
                    lab.setPixmap(pic)
                    lab.setAlignment(Qt.AlignCenter)
                    
                    self.table.setCellWidget(row,0,lab)
                    self.table.resizeRowToContents(row)

                    # index=self.compound_line-1
                    # while index>0:
                    #     self.table.removeColumn(index)
                    #     index-=1
            index=self.compound_line-1
            while index>0:
                self.table.removeColumn(index)
                index-=1

        else:
            for row in range(self.table.rowCount()):
                frag = self.table.item(row,0).text() if self.table.item(row, 0) is not None else ""
                if not frag:
                    continue 
                if row not in self.Complete:
                    pic=ChemOperator.Combine(self.parent_structure,
                                        self.combined_header[:self.compound_line:],
                                        frag,
                                        output=QPixmap,
                                        Size=ChemOperator.Normal_In_Table)
                else:
                    pic=ChemOperator.ShowNormalStructure(frag,out=True)
                if pic is None:
                    continue
                if self.table.item(row,0) is not None:
                    self.table.item(row,0).setText("")
                lab=QLabel()
                lab.setPixmap(pic)
                lab.setAlignment(Qt.AlignCenter)
                self.table.setCellWidget(row,0,lab)
                self.table.resizeRowToContents(row)
        self.table.resizeColumnToContents(0)
        self.table.setHorizontalHeaderLabels(["Compound"]+self.text_headers)
    def Smiles2StructureSeparately(self):
        
        self.setCache2Data()#绘图之前先保存一下文本
        self.isShowingPicture=True
        for row in range(self.table.rowCount()):
            if row in self.Complete:
                continue
                # item=self.table.item(row,0)
                # if (smiles:=item.text())=='':
                #     continue
                # img=ChemOperator.ShowNormalStructure(smiles,out=True)
                # if img is None:
                #     continue
                # lab=QLabel()
                # lab.setPixmap(img)
                # lab.setAlignment(Qt.AlignCenter)
                # self.table.setCellWidget(row,index,lab)
                # item.setText('')
                # self.table.resizeColumnToContents(0)

            for index in range(self.compound_line):
                item=self.table.item(row,index)
                if item is not None:
                    if (smiles:=item.text())=='':
                        continue
                    img=ChemOperator.ShowFragment(smiles,ChemOperator.Fragment_In_Table)
                    if img is None:
                        continue
                    lab=QLabel()
                    lab.setPixmap(img)
                    lab.setAlignment(Qt.AlignCenter)
                    self.table.setCellWidget(row,index,lab)
                    item.setText('')
                self.table.resizeRowToContents(row)
            self.table.resizeColumnToContents(0)
    def GetModel(self):
        data={"header":self.text_headers,"context":[]}
        for row in range(self.table.rowCount()):
            data["context"].append([self.table.item(row,col).text() for col in range(self.compound_line,self.table.columnCount())])
        aim="对照下面的表格数据填充下面的Json文件,输出必须按照下面的格式，填充所有行(已被填充过的将会和Json文件中的比较进行校对)，以同样输出字典形式的Json，后续将获取'Context'里面的数据\n"
        aim+=json.dumps(data)
        clipboard = QApplication.clipboard()
        clipboard.setText(aim)
    def Structure2Smiles(self):#基本重新建表
        for row in range(self.row):
            for index in range(self.compound_line):
                if self.table.cellWidget(row,index) is not None:
                    self.table.setCellWidget(row,index,None)
        self.Refresh()
        self.isShowingPicture=False
        self.table.setHorizontalHeaderLabels(self.combined_header)
    def Refresh(self):
        self.generateCacheFromData()
        self.loadCache()
    def CopyContext(self):
        data={"header":self.combined_header,'context':self.string_data,"Compound_Line":self.compound_line}
        dump_message=json.dumps(data)
        clipboard = QApplication.clipboard()
        clipboard.setText(dump_message)
    def PasteContext(self):
        clipboard = QApplication.clipboard()
        text = clipboard.text()
        if not text:
            return
        try:
            data=json.loads(text)
        except json.JSONDecodeError:
            return
        if "header" in data and "context" in data:
            if len(data["header"])==len(self.text_headers):
                for index,header in enumerate(data["header"]):
                    if header in self.text_headers:
                        h_index=self.combined_header.index(header)
                        for row in range(self.table.rowCount()):
                            item=self.table.item(row,h_index)
                            if item is not None:
                                if item.text()!='' and item.text()!=data["context"][row][index]:
                                    item.setText("")
                                else:
                                    item.setText(data["context"][row][index])
                            else:
                                item=QTableWidgetItem(data["context"][row][index])
                                self.table.setItem(item)
            else:
                max_row=len(data["context"])
                self.table.setRowCount(max_row)
                for index,header in enumerate(data["header"]):
                    if header in self.combined_header:
                        h_index=self.combined_header.index(header)
                        for row in range(max_row):
                            item=self.table.item(row,h_index)
                            if item is not None:
                                item.setText(data["context"][row][index])
                            else:
                                item=QTableWidgetItem(data["context"][row][index])
                                self.table.setItem(item)
    def combineWidget(self):
        for widget in self.table.selectedItems():
            row=widget.row()
            if row not in self.Complete:
                self.Complete.add(row)
                if self.compound_line!=1:
                    self.table.setSpan(row, 0, 1, self.compound_line)
                widget.setBackground(QColor(0, 255, 128))
    def splitWidget(self):
        for widget in self.table.selectedItems():
            row=widget.row()
            if row in self.Complete:
                self.Complete.remove(row)
                if self.compound_line!=1:
                    self.table.clearSpan(row, 0) 
                widget.setBackground(QColor(255, 255, 255))

    def keyPressEvent(self, event):
        if event.modifiers() == Qt.ControlModifier and event.key() == Qt.Key_S:
            self.setCache2Data()
        else:
            super().keyPressEvent(event)
class WarningMessageBox(QDialog):
    """
    自定义消息框，固定大小，包含图标、文本、Yes/No按钮，默认按钮为No。
    按钮铺满底部，均匀分布。
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("确认删除")
        self.setFixedSize(220,50)

        # 主布局
        main_layout = QVBoxLayout(self)

        # 图标 + 文本的水平布局
        content_layout = QHBoxLayout()
        main_layout.addLayout(content_layout)

        # 图标（使用标准警告图标）
        icon_label = QLabel()
        icon = self.style().standardIcon(QStyle.SP_MessageBoxWarning)
        pixmap = icon.pixmap(48, 48)  # 图标大小
        icon_label.setPixmap(pixmap)
        icon_label.setAlignment(Qt.AlignTop | Qt.AlignHCenter)
        content_layout.addWidget(icon_label)

        # 文本标签
        text_label = QLabel("确定要删除该节点？")
        text_label.setWordWrap(True)
        text_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)
        content_layout.addWidget(text_label)

        # 按钮盒（Yes/No）
        button_box = QDialogButtonBox(QDialogButtonBox.Yes | QDialogButtonBox.No)

        # --- 关键修改：让按钮铺满底部 ---
        button_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        for button in button_box.buttons():
            button.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        # 设置默认按钮为 No
        no_button = button_box.button(QDialogButtonBox.No)
        no_button.setDefault(True)
        no_button.setAutoDefault(True)

        # 连接信号
        button_box.accepted.connect(self.accept)   # Yes 按钮触发 accept
        button_box.rejected.connect(self.reject)   # No 按钮触发 reject

        main_layout.addWidget(button_box)

