import json
import os

from PySide6.QtWidgets import (QFileDialog, QGraphicsScene, QMainWindow, QMenu, QMessageBox)
from PySide6.QtGui import (QBrush, QCloseEvent, QColor,QCursor
                           ,QKeyEvent, QPainter,QImage)
from PySide6.QtCore import QPoint, QPointF,Qt,QRectF

from cWidgets.ChemSupport import ChemOperator


from .Graphics import NodeItem, cGraphicsView
from .cDialog import GlobalDataDialog,ImageTextTableDialog




class cMainWindow(QMainWindow):
    ConvertPngAfterLoading=True
    DPI=-1
    RenderBg="/"
    g_LastSave=''
    def __init__(self):
        super().__init__()
        self.__sense=QGraphicsScene()
        # self.__sense.setSceneRect(0, 0, 600, 400)
        self.__viewer=cGraphicsView(self.__sense)
        self.__viewer.setRenderHint(QPainter.Antialiasing)
        self.setCentralWidget(self.__viewer)
        self.setContextMenuPolicy(Qt.CustomContextMenu)
        self.customContextMenuRequested.connect(self.CreateMenu)

        self.dataDict={}
        self.comment=""
    def keyPressEvent(self, event:"QKeyEvent"):
        key=event.key()
        if event.key() == Qt.Key_S and event.modifiers() == Qt.ControlModifier:
            self.Save(self.lastSave_f)
        
        return super().keyPressEvent(event)
    @property
    def lastSave(self):
        if isinstance(cMainWindow.g_LastSave,str) and cMainWindow.g_LastSave!='':
            return os.path.dirname(cMainWindow.g_LastSave)
        else:
            return ''
    def CreateMenu(self,pos: QPoint):

        menu = QMenu(self)
        action_print = menu.addAction("新建节点")
        action_print.triggered.connect(self.Create)
        action_clear = menu.addAction("清空节点")
        action_clear.triggered.connect(self.Clear)
        action_save = menu.addAction("保存")
        action_save.triggered.connect(self.Save)
        action_load = menu.addAction("加载")
        action_load.triggered.connect(self.Load)

        action_load = menu.addAction("全部尝试转化为图片")
        action_load.triggered.connect(self.All2Pic)

        action_load = menu.addAction("全部显示名字")
        action_load.triggered.connect(self.All2Str)

        action_setting = menu.addAction("设置全局数据")
        action_setting.triggered.connect(self.SetGlobalData)

        action_updata = menu.addAction("刷新")
        action_updata.triggered.connect(self.FixUpdate)

        action_clip=menu.addAction("保存图片")
        action_clip.triggered.connect(self.grab_scene)
         #  在鼠标点击的位置显示菜单
        menu.exec_(self.mapToGlobal(pos))
    def Create(self):
        pos = self.__viewer.mapToScene(self.__viewer.mapFromGlobal(QCursor.pos()))
        item=NodeItem(self,default_smallest=(0, 0, 300, 175))
        item.setPos(pos)                  
        item.setBrush(QBrush(QColor(100, 150, 200, 150))) 
        self.__sense.addItem(item)  
    def Clear(self):
        NodeItem._GlobalConnect.clear()
        NodeItem._GlobalGroups.clear()
        self.__sense.clear()
    def Save(self,path=None):
        if isinstance(path,str) and os.path.exists(path):
            pass
        else:
            path, _=QFileDialog.getSaveFileName(self,"保存位置",self.lastSave,"JSON文件 (*.json)")
            if path=='' or not path:
                return
            cMainWindow.g_LastSave=path
        data={
            "Node":[],
            "Relation":[],
            "dataTable":{},
            "DocTable":{}
        }
        for c in NodeItem._GlobalGroups:
            pos = c.pos()      
            rect = c.rect() 
            data["Node"].append({
                "Id":hash(c),
                "Name":c.Name,
                "Smiles":c.smiles,
                "Src":c.src,
                "Comment":c.comment,
                "Pos":[pos.x(),pos.y(),rect.x(),rect.y(),rect.width(),rect.height()],
                "Type":c._type
            })
            if '' in c.data:
                del c.data['']
            if len(c.data)!=0:
                data["dataTable"][hash(c)]=c.data
            if c.relativeTable is not None:
                if (table_data:=c.relativeTable.Serialize()) is not None:
                    data["DocTable"][hash(c)]=table_data
            
        for c in NodeItem._GlobalConnect:
            Context={
                "from_node":hash(c.from_node),
                "from_type" :c.from_type,
                "to_node" :hash(c.to_node),
                "to_type":c.to_type,
                "relation_type":c.current_style_index
            }
            if c.control_offset!=20:
                Context["control_offset"]=c.control_offset
            data["Relation"].append(
                Context
            )
            
        if '' in self.dataDict:
            del self.dataDict
        if len(self.dataDict)>0:
            data["g_table"]=self.dataDict
        if self.comment is not None:
            data["g_comment"]=self.comment
        with open(path,'w') as f:
            json.dump(data,f,indent=2)
    def Load(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "加载", self.lastSave, "JSON文件 (*.json)"
        )

        if not file_path:
            return
        if cMainWindow.g_LastSave=='':
            cMainWindow.g_LastSave=file_path
        try:
            with open(file_path,'r') as f:
                data=json.load(f)
            cMainWindow.g_LastSave=file_path
            if "Node" not in data  or "dataTable" not in data or  "Relation" not in data:
                raise ValueError()
        except json.JSONDecodeError:
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("警告")
            msg_box.setText("加载Json错误")
            msg_box.setIcon(QMessageBox.Warning)
            return
        except ValueError:
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("警告")
            msg_box.setText("Json格式不正确")
            msg_box.setIcon(QMessageBox.Warning)
            return
        except:
            msg_box = QMessageBox(self)
            msg_box.setWindowTitle("警告")
            msg_box.setText("未知错误")
            msg_box.setIcon(QMessageBox.Warning)
            return
        mapping={}
        for item_data in data["Node"]:
            item=NodeItem(self,default_smallest=(0, 0, 300, 175),Type=item_data.get("Type","N"))
            item.setPos(QPointF(item_data["Pos"][0],item_data["Pos"][1]))    
            # item.setBrush(QBrush(QColor(100, 150, 200, 150))) 
            item.setRect(item_data["Pos"][2],item_data["Pos"][3],item_data["Pos"][4],item_data["Pos"][5])
            item.Name=item_data["Name"]
            item.smiles=item_data["Smiles"]
            item.src=item_data["Src"]
            item.comment=item_data["Comment"]
            if ((key:=item_data['Id']) in data["dataTable"]) or ((key:=str(item_data['Id'])) in data["dataTable"]):
                item.data=data["dataTable"][key] 
            self.__sense.addItem(item)
            mapping[item_data['Id']]=item
            if "DocTable" not in data:#兼容
                continue
            if ((doc_tab:=item_data['Id']) in data["DocTable"]) or ((doc_tab:=str(item_data['Id'])) in data["DocTable"]):
                item.relativeTable=ImageTextTableDialog(0,[], self.__viewer)
                item.relativeTable.Deserialize(data["DocTable"][doc_tab])
                item.setToolTip("临床前化合物(组)")
        for r in data["Relation"]:
            from_node=mapping[r["from_node"]]
            to_node=mapping[r["to_node"]]
            conn = NodeItem._Connection(from_node,r["from_type"],to_node,r["to_type"],line_style=r["relation_type"])
            self.__sense.addItem(conn)

            # 将连接加入两端节点的连接列表
            from_node.connections.append(conn)
            to_node.connections.append(conn)
        
        
        self.dataDict=data["g_table"] if "g_table" in data else {}
        self.comment=data["g_comment"] if "g_comment" in data else ''
        if cMainWindow.ConvertPngAfterLoading:
            self.All2Pic()
        # h_bar = self.__viewer.horizontalScrollBar()
        # v_bar = self.__viewer.verticalScrollBar()

        # # 设置水平滑块到中间
        # h_bar.setValue((h_bar.minimum() + h_bar.maximum()) // 2)
        # # 设置垂直滑块到中间
        # v_bar.setValue((v_bar.minimum() + v_bar.maximum()) // 2)
    def All2Pic(self):
        for item in NodeItem._GlobalGroups:
            if item.smiles is not None and not item.show_image:
                item.switch_display_mode()
    def All2Str(self):
        for item in NodeItem._GlobalGroups:
            if item.show_image:
                item.switch_display_mode()
    def SetGlobalData(self):
        global_data=GlobalDataDialog(self)
        global_data.exec_()
    def FixUpdate(self):
        self.__viewer.viewport().update()
    def closeEvent(self, event: QCloseEvent):
        reply = QMessageBox.question(
            self,
            "确认退出",
            "是否保存更改后退出？",
            QMessageBox.Yes | QMessageBox.No | QMessageBox.Cancel,
            QMessageBox.Cancel
        )
        if reply == QMessageBox.Yes:
            self.save_state()
            self.Save()     # 保存数据
            event.accept()         # 接受关闭事件，窗口将关闭
        elif reply == QMessageBox.No:
            self.save_state()
            event.accept()         # 不保存直接退出
        else:  # Cancel
            event.ignore()
    def save_state(self,save_path=r".\Data\Config.json"):
        with open(save_path,'w') as f:
            json.dump({
                "pic_size":list(ChemOperator.Core_Size),
                "window_size":[self.geometry().x(),
                               self.geometry().y(),
                               self.geometry().width(),
                               self.geometry().height()
                               ],
                "line_with":NodeItem._Connection.line_Width,
                "convert_png_after_loading":cMainWindow.ConvertPngAfterLoading,
                "last_save_file":cMainWindow.g_LastSave,
                "Sub_Compound_Size":list(ChemOperator.Normal_In_Table),
                "Sub_Fragment_Group_Size":list(ChemOperator.Fragment_In_Table),
                "Output_Picture_Background":cMainWindow.RenderBg,
                "DPI":cMainWindow.DPI
            },f,indent=2)
    def load_state(self,load_path=r".\Data\Config.json"):
        if not os.path.exists(".\Data"):
            os.makedirs(".\Data")
        data={}
        if os.path.exists(".\Data\Config.json"):
            try:
                with open(r".\Data\Config.json","r") as f:
                    data=json.load(f)
            except:
                return
        if "pic_size" in data:
            ChemOperator.Core_Size=tuple(data["pic_size"])
        if "window_size" in data:
            self.setGeometry(*data["window_size"])
        if "line_with" in data:
            NodeItem._Connection.line_Width=data["line_with"]
        if "convert_png_after_loading" in data:
            cMainWindow.ConvertPngAfterLoading=data["convert_png_after_loading"]
        if "last_save_file" in data:
            cMainWindow.g_LastSave=data["last_save_file"]
        if "Sub_Compound_Size" in data:
            ChemOperator.Normal_In_Table=tuple(data["Sub_Compound_Size"])
        if "Sub_Fragment_Group_Size" in data:
            ChemOperator.Fragment_In_Table=tuple(data["Sub_Fragment_Group_Size"])
        if "Output_Picture_Background" in data:
            cMainWindow.RenderBg=data["Output_Picture_Background"]
        if "DPI" in data:
            cMainWindow.DPI=int(data["DPI"])

    def grab_scene(self):
        scene = self.__sense
        if scene is None:
            QMessageBox.warning(self, "错误", "场景对象不存在")
            return

        scene.clearSelection()  # 可选，避免选中高亮

        source_rect = scene.itemsBoundingRect()
        if source_rect.isNull() or source_rect.width() <= 0 or source_rect.height() <= 0:
            QMessageBox.warning(self, "警告", "场景中没有可导出的内容")
            return

        # 确保场景矩形与图元边界一致（临时）
        original_scene_rect = scene.sceneRect()
        scene.setSceneRect(source_rect)

        # 创建图像
        w, h = int(source_rect.width()), int(source_rect.height())
        image = QImage(w, h, QImage.Format_ARGB32)
        try:
            if isinstance(cMainWindow.RenderBg,str):
                match (cMainWindow.RenderBg.lower()):
                    case "w"|"white":
                        image.fill(Qt.white)
                    case _:
                        image.fill(Qt.transparent)
            else:
               image.fill(QColor(*cMainWindow.RenderBg))
        except:
            image.fill(Qt.transparent)

        if cMainWindow.DPI!=-1:
            dots_per_meter = int(cMainWindow.DPI * 39.3701)
            image.setDotsPerMeterX(dots_per_meter)
            image.setDotsPerMeterY(dots_per_meter)

        painter = QPainter(image)
        painter.setRenderHint(QPainter.Antialiasing)
        # 直接使用 targetRect 和 sourceRect 映射
        scene.render(painter, QRectF(0, 0, w, h), source_rect)
        painter.end()

        # 恢复原始场景矩形
        scene.setSceneRect(original_scene_rect)

        # 保存文件
        file_name, _ = QFileDialog.getSaveFileName(self, "保存图片", "", "PNG 图片 (*.png)")
        if file_name:
            if image.save(file_name):
                QMessageBox.information(self, "成功", "                 导出成功                 ")
            else:
                QMessageBox.warning(self, "错误", f"保存失败，请检查路径：{file_name}")