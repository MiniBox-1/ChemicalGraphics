import json

from PySide6.QtWidgets import (QDialog, QGraphicsEllipseItem, QGraphicsItem, 
                               QGraphicsPathItem, QGraphicsPixmapItem, QGraphicsPolygonItem, 
                               QGraphicsRectItem, QGraphicsTextItem, QGraphicsView, QMenu, QMessageBox)
from PySide6.QtGui import (QBrush, QColor, QContextMenuEvent, 
                           QCursor, QFont, QGuiApplication, QKeySequence,
                           QKeyEvent, QPainter, QPainterPath, QPen, QPolygonF)
from PySide6.QtCore import QPoint, QPointF, QRectF, Qt

from .ChemSupport import ChemOperator
from .cDialog import PropertyTableDialog,NodeBaseDialog,TableSettingsDialog,ImageTextTableDialog



class NodeItem(QGraphicsRectItem):
    Normal    = (100, 150, 200, 150)
    I_bg      = (255, 165, 0, 150)
    II_bg     = (30, 107, 60, 150)
    III_bg    = (255, 240, 80, 150) 
    IV        = (196, 92, 26, 150)
    Marketed  = (107, 44, 138, 150)
    WithDraw  = (15, 122, 92, 150)

    _GlobalConnect:list["_Connection"]=[]
    _GlobalGroups:list["NodeItem"]=[]
    # # 默认图片大小（可根据需要调整）
    # IMAGE_SIZE = (400, 300)

    class _EditableText(QGraphicsTextItem):
        # ... 保持不变 ...
        def __init__(self, text, parent):
            super().__init__(text, parent)
            self.setFlags(QGraphicsItem.ItemIsSelectable)
            self.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)

        def focusOutEvent(self, event):
            cursor = self.textCursor()
            cursor.clearSelection()
            self.setTextCursor(cursor)
            super().focusOutEvent(event)
        def keyPressEvent(self, event: QKeyEvent):
            # 仅允许 Ctrl+C（复制），其他按键忽略
            if event.matches(QKeySequence.Copy):
                self._copy_selected_text()
            else:
                event.ignore()

        def _copy_selected_text(self):
            """将选中的文本复制到剪贴板"""
            selected_text = self.textCursor().selectedText()
            if selected_text:
                QGuiApplication.clipboard().setText(selected_text)
        def contextMenuEvent(self, event: QContextMenuEvent):
            # 彻底忽略右键菜单事件，防止弹出默认菜单
            event.ignore()

    class _AnchorPoint(QGraphicsEllipseItem):
        # ... 保持不变 ...
        def __init__(self, parent_node, anchor_type, radius=8):
            super().__init__(-radius, -radius, 2*radius, 2*radius, parent_node)
            self.parent_node = parent_node
            self.anchor_type = anchor_type
            self.setBrush(QBrush(QColor(255, 0, 0)))
            self.setPen(QPen(Qt.NoPen))
            self.setAcceptHoverEvents(True)
            self.setFlag(QGraphicsItem.ItemIsSelectable, True)

        def mousePressEvent(self, event):
            if event.button() == Qt.LeftButton:
                self.parent_node.start_connection(self)
                event.accept()
            else:
                super().mousePressEvent(event)

        def mouseMoveEvent(self, event):
            self.parent_node.update_connection(event.scenePos())
            event.accept()

        def mouseReleaseEvent(self, event):
            if event.button() == Qt.LeftButton:
                self.parent_node.end_connection(event.scenePos())
                event.accept()
            else:
                super().mouseReleaseEvent(event)

    class _Connection(QGraphicsPathItem):
        line_Width=4
        # ... 保持不变 ...
        LINE_STYLES = [
            {"name": "标记为衍生关系", "color": Qt.black, "style": Qt.SolidLine},
            {"name": "标记为代谢关系", "color": Qt.blue,  "style": Qt.DashDotLine},
            {"name": "标记为相关", "color": Qt.darkGray,  "style": Qt.DotLine},
        ]

        def __init__(self, from_node, from_type, to_node, to_type, control_offset=20,line_style=0):
            super().__init__()
            self.from_node = from_node
            self.from_type = from_type
            self.to_node = to_node
            self.to_type = to_type
            self.control_offset = control_offset
            self.setZValue(-1)
            self.setAcceptHoverEvents(True)

            self.arrow_head = QGraphicsPolygonItem(self)
            self.arrow_head.setBrush(QBrush(Qt.black))
            self.arrow_head.setPen(QPen(Qt.NoPen))
            arrow_size = NodeItem._Connection.line_Width * 5
            triangle = QPolygonF([
                QPointF(0, 0),
                QPointF(-arrow_size, -arrow_size/2),
                QPointF(-arrow_size, arrow_size/2)
            ])
            self.arrow_head.setPolygon(triangle)

            self.current_style_index = line_style
            self._apply_style(self.current_style_index)

            self.update_path()
            NodeItem._GlobalConnect.append(self)

        def _apply_style(self, index):
            style_info = self.LINE_STYLES[index]
            pen = QPen(style_info["color"],NodeItem._Connection.line_Width, style_info["style"])
            self.setPen(pen)
            self.arrow_head.setBrush(QBrush(style_info["color"]))

            self.arrow_head.setVisible(index != 2)

        def update_path(self):
            from_pos = self._anchor_scene_pos(self.from_node, self.from_type)
            to_pos = self._anchor_scene_pos(self.to_node, self.to_type)

            def offset_dir(typ):
                if typ == 'top':    return QPointF(0, -self.control_offset)
                if typ == 'bottom': return QPointF(0,  self.control_offset)
                if typ == 'left':   return QPointF(-self.control_offset, 0)
                if typ == 'right':  return QPointF( self.control_offset, 0)

            ctrl1 = from_pos + offset_dir(self.from_type)
            ctrl2 = to_pos   + offset_dir(self.to_type)
            path = QPainterPath()
            path.moveTo(from_pos)
            path.cubicTo(ctrl1, ctrl2, to_pos)
            self.setPath(path)

            if not path.isEmpty():
                angle = path.angleAtPercent(1.0)
                if self.to_type in ("top", "bottom"):
                    angle += 180
                self.arrow_head.setPos(to_pos)
                self.arrow_head.setRotation(angle)

        def _anchor_scene_pos(self, node, typ):
            for anchor in node.anchors:
                if anchor.anchor_type == typ:
                    return anchor.scenePos()
            return node.scenePos()

        def hoverEnterEvent(self, event):
            match self.current_style_index:
                case 0:
                    tooltip = f"{self.to_node.text_item.toPlainText()} is derived from {self.from_node.text_item.toPlainText()}"
                case 1:
                    tooltip = f"{self.from_node.text_item.toPlainText()} is metabolized to {self.to_node.text_item.toPlainText()}"
                case 2:
                    tooltip = f"{self.from_node.text_item.toPlainText()} is related with {self.to_node.text_item.toPlainText()}"
                case _:
                    tooltip = "Error"
            self.setToolTip(tooltip)
            super().hoverEnterEvent(event)

        def contextMenuEvent(self, event):
            menu = QMenu()
            style_actions = []
            for i, style in enumerate(self.LINE_STYLES):
                action = menu.addAction(style["name"])
                style_actions.append((action, i))
            del_action=menu.addAction("删除该关系")
            action = menu.exec_(event.screenPos())
            for act, idx in style_actions:
                if act == action:
                    self.set_style_by_index(idx)
                    break
            else:
                if action==del_action:
                    self.delete()

        def set_style_by_index(self, index):
            if 0 <= index < len(self.LINE_STYLES):
                self.current_style_index = index
                self._apply_style(index)

        def delete(self):
            # 从两端节点的连接列表中移除
            if self in self.from_node.connections:
                self.from_node.connections.remove(self)
            if self in self.to_node.connections:
                self.to_node.connections.remove(self)
            # 从全局连接列表中移除
            if self in NodeItem._GlobalConnect:
                NodeItem._GlobalConnect.remove(self)
            # 从场景中移除
            if self.scene():
                self.scene().removeItem(self)
    @property
    def Name(self):
        return self.text_item.toPlainText()

    @Name.setter
    def Name(self, data):
        self.text_item.setPlainText(data)

    @property
    def dType(self):
        return self.dType
    @dType.setter
    def dType(self,_type):
        self._type=_type
        match (_type):
            case "N":
                now=NodeItem.Normal
                if self.relativeTable is None:
                    self.setToolTip("临床前化合物")
                else:
                    self.setToolTip("临床前化合物(组)")
            case "I":
                now=NodeItem.I_bg
                self.setToolTip("一期临床")
            case "II":
                now=NodeItem.II_bg
                self.setToolTip("二期临床")
            case "III":
                now=NodeItem.III_bg
                self.setToolTip("三期临床")
            case "IV":
                now=NodeItem.IV
                self.setToolTip("四期临床")
            case "M":
                now=NodeItem.Marketed
                self.setToolTip("上市")
            case "D":
                now=NodeItem.WithDraw
                self.setToolTip("退市")
        self.setBrush(QBrush(QColor(*now)))
    def __init__(self, parent,padding=10, default_smallest=None,Type="N"):
        super().__init__()

        self.smiles = None
        self.comment = None
        self.src = None
        self.relativeTable=None
                
        self.padding = padding
        self.auto_resize = True
        self.minRect = default_smallest
        self.anchors = []
        self.data: dict = {}
        self.setFlags(QGraphicsItem.ItemIsMovable |
                      QGraphicsItem.ItemIsSelectable |
                      QGraphicsItem.ItemSendsGeometryChanges)

        self.dType=Type
        self.text_item = NodeItem._EditableText("Default", self)
        self.text_item.setTextInteractionFlags(Qt.TextEditorInteraction)
        font = QFont("Arial", 36)
        self.text_item.setFont(font)
        self.text_item.setDefaultTextColor(Qt.black)
        self.text_item.document().contentsChanged.connect(self._on_text_changed)

        # 新增：图片相关属性
        self.image_item = None           # QGraphicsPixmapItem
        self.show_image = False           # 当前是否显示图片
        self.last_rendered_smiles = None  # 最后一次渲染图片所用的 SMILES

        self.connections = []
        self.temp_connection = None
        self.drag_start_anchor = None

        if default_smallest is not None:
            self.setRect(*default_smallest)
        else:
            self.minRect = (0, 0, 100, 50)

        NodeItem._GlobalGroups.append(self)
        self._create_anchors()
        self._adjust_size_to_text()
    # ---------- 锚点创建与更新 ----------
    def _create_anchors(self):
        for typ in ('top', 'bottom', 'left', 'right'):
            anchor = self._AnchorPoint(self, typ)
            self.anchors.append(anchor)
        self._update_anchor_positions()

    def _update_anchor_positions(self):
        r = self.rect()
        cx = r.center().x()
        cy = r.center().y()
        positions = {
            'top':    QPointF(cx, r.top()),
            'bottom': QPointF(cx, r.bottom()),
            'left':   QPointF(r.left(), cy),
            'right':  QPointF(r.right(), cy)
        }
        for anchor in self.anchors:
            anchor.setPos(positions[anchor.anchor_type])

    def _on_text_changed(self):
        if self.auto_resize and not self.show_image:
            self._adjust_size_to_text()

    def _adjust_size_to_text(self):
        text_rect = self.text_item.boundingRect()
        new_width = max(text_rect.width() + 2 * self.padding, self.minRect[2])
        new_height = max(text_rect.height() + 2 * self.padding, self.minRect[3])
        current = self.rect()
        new_rect = QRectF(current.x(), current.y(), new_width, new_height)
        self.setRect(new_rect)

    # ---------- 图片生成 ----------
    def generate_image(self):
        """根据当前 SMILES 生成图片项，若已存在且 SMILES 未变则直接返回 True"""
        if not self.smiles:
            return False
        if self.last_rendered_smiles == self.smiles and self.image_item is not None:
            return True  # 已有当前 SMILES 的图片

        # pixmap = ChemOperator.smiles_to_qpixmap(self.smiles, self.IMAGE_SIZE)
        pixmap=ChemOperator.ShowCore(self.smiles,ChemOperator.Core_Size)
        if pixmap is None or pixmap.isNull():
            msg_box = QMessageBox(self.scene().views()[0])
            msg_box.setWindowTitle("RDkit转换失败")
            msg_box.setText(f"无法将Smiles:{self.smiles} 转换为图片")
            msg_box.setIcon(QMessageBox.Warning) 
            msg_box.setMinimumSize(400, 200)

        
            msg_box.setStandardButtons(QMessageBox.Ok)
            msg_box.setDefaultButton(QMessageBox.Ok)

            # 显示对话框（阻塞）
            msg_box.exec_()

            return False

        if self.image_item is None:
            self.image_item = QGraphicsPixmapItem(pixmap, self)
            self.image_item.setVisible(False)
        else:
            self.image_item.setPixmap(pixmap)

        self.last_rendered_smiles = self.smiles
        return True

    def _center_image(self):
        """将图片居中于当前矩形"""
        if self.image_item and self.image_item.isVisible():
            rect = self.rect()
            img_rect = self.image_item.boundingRect()
            new_x = (rect.width() - img_rect.width()) / 2
            new_y = (rect.height() - img_rect.height()) / 2
            self.image_item.setPos(new_x, new_y)

    # ---------- 切换显示模式 ----------
    def switch_display_mode(self,UpdataForce=False):
        """在文本和图片显示之间切换"""
        if not self.smiles:
            return  # 无 SMILES 无法显示图片
        if UpdataForce and self.show_image:
            if self.generate_image():
                # 调整矩形大小适应图片（保持 padding）
                img_size = self.image_item.pixmap().size()
                new_width = img_size.width() + 2 * self.padding
                new_height = img_size.height() + 2 * self.padding
                current = self.rect()
                self.setRect(current.x(), current.y(), new_width, new_height)
                return
            else:
                if self.image_item:
                    self.image_item.setVisible(False)
                    self.text_item.setVisible(True)
                    self.show_image = False
                    self._adjust_size_to_text()
        else:
            if self.show_image:
                # 切换到文本
                if self.image_item:
                    self.image_item.setVisible(False)
                self.text_item.setVisible(True)
                self.show_image = False
                self._adjust_size_to_text()
            else:
                # 切换到图片
                if not self.generate_image():
                    # 图片生成失败，可弹出提示（此处简化）
                    return
                self.text_item.setVisible(False)
                self.image_item.setVisible(True)
                self.show_image = True

                # 调整矩形大小适应图片（保持 padding）
                img_size = self.image_item.pixmap().size()
                new_width = img_size.width() + 2 * self.padding
                new_height = img_size.height() + 2 * self.padding
                current = self.rect()
                self.setRect(current.x(), current.y(), new_width, new_height)

    # ---------- 重写 setRect ----------
    def setRect(self, *args, **kwargs):
        super().setRect(*args, **kwargs)
        self._center_text()
        self._center_image()
        self._update_anchor_positions()
        for conn in self.connections:
            conn.update_path()

    def _center_text(self):
        if not self.text_item or self.rect().isNull():
            return
        tr = self.text_item.boundingRect()
        new_x = (self.rect().width() - tr.width()) / 2
        new_y = (self.rect().height() - tr.height()) / 2
        self.text_item.setPos(new_x, new_y)

    def itemChange(self, change, value):
        if change == QGraphicsItem.ItemPositionChange:
            for conn in self.connections:
                conn.update_path()
        elif change in (QGraphicsItem.ItemScaleChange, QGraphicsItem.ItemTransformChange):
            self._center_text()
            self._center_image()
            self._update_anchor_positions()
        return super().itemChange(change, value)

    def mouseDoubleClickEvent(self, event):
        dialog = NodeBaseDialog(self.text_item.toPlainText(), self.smiles,
                                self.comment, self.src, self.scene().views()[0])
        if dialog.exec() == QDialog.Accepted:
            old_smiles = self.smiles
            self.text_item.setPlainText(dialog.id)
            self.smiles = dialog.smiles
            self.comment = dialog.comment
            self.src = dialog.src

            if self.smiles != old_smiles:
                self.last_rendered_smiles = None  # 强制重新生成
                if self.show_image:
                    self.switch_display_mode(True)    # 重新进入图片模式（会重新生成）

    def start_connection(self, anchor):
        self.drag_start_anchor = anchor
        path = QPainterPath()
        path.moveTo(anchor.scenePos())
        path.lineTo(anchor.scenePos())
        self.temp_connection = QGraphicsPathItem()
        self.temp_connection.setPath(path)
        self.temp_connection.setPen(QPen(Qt.gray, 1, Qt.DotLine))
        self.scene().addItem(self.temp_connection)

    def update_connection(self, scene_pos):
        if self.temp_connection is not None and self.drag_start_anchor is not None:
            path = QPainterPath()
            path.moveTo(self.drag_start_anchor.scenePos())
            path.lineTo(scene_pos)
            self.temp_connection.setPath(path)

    def end_connection(self, scene_pos):
        if self.temp_connection is None:
            return

        self.scene().removeItem(self.temp_connection)
        self.temp_connection = None

        items = self.scene().items(scene_pos)
        target_anchor = None
        for item in items:
            if isinstance(item, self._AnchorPoint) and item is not self.drag_start_anchor:
                target_anchor = item
                break

        if target_anchor is not None:
            from_node = self.drag_start_anchor.parent_node
            from_type = self.drag_start_anchor.anchor_type
            to_node = target_anchor.parent_node
            to_type = target_anchor.anchor_type

            conn = self._Connection(from_node, from_type, to_node, to_type)
            self.scene().addItem(conn)

            from_node.connections.append(conn)
            to_node.connections.append(conn)

        self.drag_start_anchor = None

    def contextMenuEvent(self, event):
        menu = QMenu()
        action_property = menu.addAction("属性")
        action_del = menu.addAction("删除")
        if self.relativeTable:
            action_table=menu.addAction("查看表")
            action_readd_table = menu.addAction("重新添加表")
        else:
            action_table = menu.addAction("添加表")
        
        if self.smiles:
            if self.show_image:
                action_switch = menu.addAction("显示文本")
            else:
                action_switch = menu.addAction("转换为图片")
        match (self._type):
            case "N":
                action_changeType = menu.addAction("标记为一期")
            case "I":
                action_changeType = menu.addAction("标记为二期")
            case "II":
                action_changeType = menu.addAction("标记为三期")
            case "III":
                action_changeType = menu.addAction("标记为四期")
            case "IV":
                action_changeType = menu.addAction("标记为上市")
            case "M":
                action_changeType = menu.addAction("标记为退市")
            case "D":
                action_changeType = menu.addAction("标记为临床前")

        action = menu.exec_(event.screenPos())

        if action == action_property:
            parent_widget = self.scene().views()[0] if self.scene() else None
            dialog = PropertyTableDialog(self, parent_widget)
            dialog.exec_()
        elif self.relativeTable and action==action_readd_table:
            self.SetRelativeTable(True)
        elif action==action_table:
            self.SetRelativeTable()
        elif action == action_del:
            self.deleteNode()
        elif self.smiles and action == action_switch:
            self.switch_display_mode()
        elif action==action_changeType:
            self.SwitchType()
    def deleteNode(self):
 
        views = self.scene().views()
        parent = views[0] if views else None
        reply = QMessageBox.warning(
            parent,
            "确认删除",
            "确定要删除该节点？".center(30),
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.Yes
        )
        if reply == QMessageBox.StandardButton.Yes:
            if self.temp_connection is not None:
                scene = self.scene()
                if scene:
                    scene.removeItem(self.temp_connection)
                self.temp_connection = None
                self.drag_start_anchor = None

            while len(self.connections) > 0:
                item = self.connections.pop()
                other = item.to_node if item.from_node is self else item.from_node
                other.connections.remove(item)
                if item in NodeItem._GlobalConnect:
                    NodeItem._GlobalConnect.remove(item)
                scene = self.scene()
                if scene and item.scene() == scene:
                    scene.removeItem(item)

            if self in NodeItem._GlobalGroups:
                NodeItem._GlobalGroups.remove(self)

            scene = self.scene()
            if scene:
                scene.removeItem(self)
    def SetRelativeTable(self,forece_updata=False):
        if not self.relativeTable or forece_updata:
            s=TableSettingsDialog(allow_auto=bool(self.smiles))
            result=s.exec()
            if result==QDialog.Accepted:
                setting=s.setting
                if setting["Auto"]:
                    if self.smiles is None:
                        raise ValueError("self.smiles can't be None")
                    self.relativeTable=ImageTextTableDialog(
                        setting['gap_rows'],
                        setting['headers'],
                        parent=self.scene().views()[0],
                        smiles=self.smiles
                    )
                else:
                    self.relativeTable=ImageTextTableDialog(
                            setting['gap_rows'],
                            setting['headers'],
                            parent=self.scene().views()[0],
                            x_len=setting['x_rows'],
                            r_len=setting['gap_columns'],
                           
                        )
                    if self.relativeTable is not None and self.smiles is not None:
                        self.relativeTable.parent_structure=self.smiles
                self.relativeTable.exec()
                # self.relativeTable.show()
        else:
            if self.relativeTable is not None and self.smiles is not None:
                    self.relativeTable.parent_structure=self.smiles
            self.relativeTable.exec()
            # self.relativeTable.show()
        if self.relativeTable is not None and self._type=='N':
            self.setToolTip("临床前化合物(组)")
        else:
            self.setToolTip("临床前化合物")
    def SwitchType(self):
        match self._type:
            case "N":
                self.dType="I"
            case "I":
                self.dType="II"
            case "II":
                self.dType="III"
            case "III":
                self.dType="IV"
            case "IV":
                self.dType="M"
            case "M":
                self.dType="D"
            case "D":
                self.dType="N"
    def __hash__(self):
        return super().__hash__()
    
class cGraphicsView(QGraphicsView):
    def __init__(self, scene, parent=None):
        super().__init__(scene, parent)
        self.setRenderHint(QPainter.Antialiasing)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)
        self.setResizeAnchor(QGraphicsView.AnchorUnderMouse)
        self.zoom_factor = 1.15
        self.panning = False
        self.last_pan_point = QPoint()

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # 检查鼠标位置是否有图元
            item = self.itemAt(event.pos())
            if item is None:  # 空白区域
                self.panning = True
                self.last_pan_point = event.pos()
                self.setCursor(QCursor(Qt.ClosedHandCursor))
                event.accept()  # 阻止事件继续传递
                return
        # 非空白区域左键或其他按键，调用基类处理
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event):
        if self.panning and event.buttons() == Qt.LeftButton:
            # 计算偏移量
            delta = event.pos() - self.last_pan_point
            # 调整滚动条
            h_bar = self.horizontalScrollBar()
            v_bar = self.verticalScrollBar()
            h_bar.setValue(h_bar.value() - delta.x())
            v_bar.setValue(v_bar.value() - delta.y())
            self.last_pan_point = event.pos()
            event.accept()
        else:
            super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event):
        if event.button() == Qt.LeftButton and self.panning:
            self.panning = False
            self.setCursor(QCursor(Qt.ArrowCursor))
            event.accept()
        else:
            super().mouseReleaseEvent(event)

    def wheelEvent(self, event):
        # 滚轮缩放（可选，按住 Ctrl 缩放或直接缩放）
        if event.modifiers() == Qt.ControlModifier:
            zoom_in = event.angleDelta().y() > 0
            if zoom_in:
                self.scale(self.zoom_factor, self.zoom_factor)
            else:
                self.scale(1 / self.zoom_factor, 1 / self.zoom_factor)
        else:
            super().wheelEvent(event)  # 默认滚动行为
