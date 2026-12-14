import os
import unittest
import logging
import vtk, qt, ctk, slicer
from slicer.ScriptedLoadableModule import *
from slicer.util import VTKObservationMixin
import numpy as np
import math

# ==============================================================================
#  CLASS 1: METADATA
# ==============================================================================
class gotxuongham(ScriptedLoadableModule):
    def __init__(self, parent):
        ScriptedLoadableModule.__init__(self, parent)
        parent.title = "Gọt Xương Hàm Version 1"
        parent.categories = ["Orthognathic Surgery"]
        parent.dependencies = []
        parent.contributors = ["Tuna"]
        parent.helpText = """
        Module tích hợp:
        1. Gọt hàm V-line (Angle reduction).
        2. Trượt cằm (Genioplasty).
        """
        self.parent = parent

# ==============================================================================
#  CLASS 2: GUI WIDGET (ĐÃ SẮP XẾP LẠI THEO QUY TRÌNH MỚI)
# ==============================================================================
class gotxuonghamWidget(ScriptedLoadableModuleWidget, VTKObservationMixin):
    def __init__(self, parent=None):
        ScriptedLoadableModuleWidget.__init__(self, parent)
        VTKObservationMixin.__init__(self)
        self.logic = None
        self._currentMode = 3 

    def _styleButton(self, btn, variant="primary", tooltip=None, size="md"):
        """Áp dụng style nhất quán cho các nút bấm theo vai trò UX."""
        palettes = {
            "primary": ("#2563EB", "#1D4ED8", "#1E40AF", "#FFFFFF", "1px solid #1D4ED8"),
            "secondary": ("#F8FAFC", "#EFF6FF", "#DBEAFE", "#1E293B", "1px solid #CBD5E1"),
            "success": ("#16A34A", "#15803D", "#166534", "#FFFFFF", "1px solid #15803D"),
            "accent": ("#0891B2", "#0E7490", "#155E75", "#FFFFFF", "1px solid #0E7490"),
        }
        bg, hover, pressed, fg, border = palettes.get(variant, palettes["primary"])
        min_h = 36 if size == "lg" else 30
        font_sz = "12.5px" if size == "lg" else "12px"
        btn.setCursor(qt.Qt.PointingHandCursor)
        btn.setMinimumHeight(min_h)
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {bg};
                color: {fg};
                border: {border};
                border-radius: 7px;
                padding: 6px 14px;
                font-size: {font_sz};
                font-weight: 600;
            }}
            QPushButton:hover {{
                background-color: {hover};
            }}
            QPushButton:pressed {{
                background-color: {pressed};
            }}
            QPushButton:disabled {{
                background-color: #E2E8F0;
                color: #94A3B8;
                border: 1px solid #CBD5E1;
            }}
        """)
        if tooltip:
            btn.setToolTip(tooltip)

    def _createSection(self, parentLayout, title, collapsed=False):
        """Tạo ctkCollapsibleButton chuẩn với padding gọn gàng."""
        section = ctk.ctkCollapsibleButton()
        section.text = title
        section.collapsed = collapsed
        parentLayout.addWidget(section)
        layout = qt.QFormLayout(section)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(9)
        layout.setFieldGrowthPolicy(qt.QFormLayout.ExpandingFieldsGrow)
        return section, layout

    def _createNodeSelector(self, nodeTypes, noneEnabled=False, tooltip="", defaultName=None):
        """Tạo qMRMLNodeComboBox chuẩn với tùy chọn chọn sẵn node mặc định nếu có."""
        selector = slicer.qMRMLNodeComboBox()
        selector.nodeTypes = nodeTypes
        selector.noneEnabled = noneEnabled
        selector.addEnabled = False
        selector.removeEnabled = False
        selector.setMRMLScene(slicer.mrmlScene)
        if tooltip:
            selector.setToolTip(tooltip)
        if defaultName:
            node = slicer.mrmlScene.GetFirstNodeByName(defaultName)
            if node:
                selector.setCurrentNode(node)
        return selector

    def setup(self):
        ScriptedLoadableModuleWidget.setup(self)
        self.logic = gotxuonghamLogic()

        # --- Container chính ---
        uiWidget = qt.QWidget()
        uiWidget.setObjectName("gotHamRoot")
        uiWidget.setStyleSheet("""
            #gotHamRoot {
                background-color: #F1F5F9;
            }
            #gotHamRoot QLabel {
                color: #334155;
                background: transparent;
                font-size: 12px;
            }
            #gotHamRoot QGroupBox {
                background-color: #FFFFFF;
                border: 1px solid #E2E8F0;
                border-radius: 10px;
                margin-top: 12px;
                padding: 12px 10px 10px 10px;
                font-weight: 700;
                font-size: 12px;
                color: #0F172A;
            }
            #gotHamRoot QGroupBox::title {
                subcontrol-origin: margin;
                subcontrol-position: top left;
                left: 12px;
                padding: 2px 8px;
                background-color: #EFF6FF;
                color: #1E40AF;
                border: 1px solid #BFDBFE;
                border-radius: 6px;
                font-weight: 700;
                font-size: 11px;
            }
            #gotHamRoot ctkCollapsibleButton {
                background-color: #FFFFFF;
                border: 1px solid #CBD5E1;
                border-radius: 10px;
                padding: 6px 10px;
                font-weight: 700;
                font-size: 12px;
                color: #0F172A;
            }
            #gotHamRoot ctkCollapsibleButton:hover {
                border-color: #60A5FA;
                background-color: #F8FAFC;
            }
            #gotHamRoot ctkCollapsibleButton:checked {
                border-color: #93C5FD;
            }
            #gotHamRoot QLineEdit,
            #gotHamRoot QTextEdit,
            #gotHamRoot QDoubleSpinBox {
                background-color: #F8FAFC;
                color: #0F172A;
                border: 1px solid #CBD5E1;
                border-radius: 6px;
                padding: 5px 8px;
                font-size: 12px;
            }
            #gotHamRoot QLineEdit:focus,
            #gotHamRoot QTextEdit:focus,
            #gotHamRoot QDoubleSpinBox:focus {
                border: 1.5px solid #2563EB;
                background-color: #FFFFFF;
            }
            #gotHamRoot QRadioButton {
                color: #1E293B;
                spacing: 6px;
                font-size: 12px;
                font-weight: 500;
                background: transparent;
            }
        """)
        self.layout.addWidget(uiWidget)
        mainLayout = qt.QVBoxLayout(uiWidget)
        mainLayout.setContentsMargins(8, 8, 8, 8)
        mainLayout.setSpacing(10)

        # --- HEADER BANNER ---
        headerFrame = qt.QFrame()
        headerFrame.setStyleSheet("""
            QFrame {
                background: qlineargradient(
                    x1:0, y1:0, x2:1, y2:1,
                    stop:0 #0F172A,
                    stop:0.55 #1E3A8A,
                    stop:1 #0E7490
                );
                border: 1px solid #1E40AF;
                border-radius: 12px;
            }
        """)
        headerLayout = qt.QVBoxLayout(headerFrame)
        headerLayout.setContentsMargins(14, 12, 14, 12)
        headerLayout.setSpacing(6)

        headerTopRow = qt.QHBoxLayout()
        headerTopRow.setSpacing(8)
        titleLabel = qt.QLabel("GỌT XƯƠNG HÀM & TRƯỢT CẰM")
        titleLabel.setStyleSheet("color: #FFFFFF; font-size: 15px; font-weight: 800; letter-spacing: 0.4px; border: none;")
        badgeLabel = qt.QLabel("V1.0 • 3D Slicer")
        badgeLabel.setStyleSheet("""
            color: #E0F2FE;
            background-color: rgba(255, 255, 255, 0.16);
            border: 1px solid rgba(255, 255, 255, 0.28);
            border-radius: 10px;
            padding: 2px 9px;
            font-size: 10px;
            font-weight: 700;
        """)
        reloadButton = qt.QPushButton("↻ Reload")
        reloadButton.setCursor(qt.Qt.PointingHandCursor)
        reloadButton.setToolTip("Reload lại code module gotxuongham mà không cần tắt 3D Slicer")
        reloadButton.setStyleSheet("""
            QPushButton {
                color: #FFFFFF;
                background-color: rgba(255, 255, 255, 0.16);
                border: 1px solid rgba(255, 255, 255, 0.35);
                border-radius: 8px;
                padding: 3px 10px;
                font-size: 11px;
                font-weight: 700;
            }
            QPushButton:hover {
                background-color: rgba(255, 255, 255, 0.28);
            }
            QPushButton:pressed {
                background-color: rgba(255, 255, 255, 0.10);
            }
        """)
        reloadButton.connect("clicked(bool)", lambda: slicer.util.reloadScriptedModule(getattr(self, "moduleName", "gotxuongham")))

        headerTopRow.addWidget(titleLabel)
        headerTopRow.addStretch(1)
        headerTopRow.addWidget(badgeLabel)
        headerTopRow.addWidget(reloadButton)

        subtitleLabel = qt.QLabel("Quy trình: MSP  →  Đo đạc  →  Genioplasty  →  Tính Go  →  V-Line  →  Guide & STL")
        subtitleLabel.setWordWrap(True)
        subtitleLabel.setStyleSheet("color: #BAE6FD; font-size: 11px; font-weight: 500; border: none;")
        headerLayout.addLayout(headerTopRow)
        headerLayout.addWidget(subtitleLabel)
        mainLayout.addWidget(headerFrame)

        # --- SECTION 0: DỮ LIỆU ĐẦU VÀO & CHẾ ĐỘ MSP ---
        inputGroup = qt.QGroupBox("Thiết lập chung")
        inputGroupLayout = qt.QFormLayout(inputGroup)
        inputGroupLayout.setContentsMargins(10, 12, 10, 10)
        inputGroupLayout.setSpacing(9)
        inputGroupLayout.setFieldGrowthPolicy(qt.QFormLayout.ExpandingFieldsGrow)

        modeLayout = qt.QHBoxLayout()
        modeLayout.setSpacing(12)
        self.radio3pt = qt.QRadioButton("3 Điểm (Na, Ba, Op)")
        self.radio3pt.setChecked(True)
        self.radio4pt = qt.QRadioButton("4 Điểm (Na, Ba, Op, IF)")
        modeLayout.addWidget(self.radio3pt)
        modeLayout.addWidget(self.radio4pt)
        modeLayout.addStretch(1)
        inputGroupLayout.addRow("Chế độ MSP:", modeLayout)

        self.mandibleSelector = self._createNodeSelector(
            ["vtkMRMLModelNode"],
            noneEnabled=True,
            tooltip="Chọn mô hình xương hàm gốc (mặc định: Mandible).",
            defaultName="Mandible",
        )
        inputGroupLayout.addRow("Xương hàm (Mandible):", self.mandibleSelector)

        self.selectorMe = self._createNodeSelector(
            ["vtkMRMLMarkupsFiducialNode"],
            noneEnabled=True,
            tooltip="Chọn điểm mốc Me (Menton) dùng cho Genioplasty.",
            defaultName="Me",
        )
        inputGroupLayout.addRow("Điểm mốc Me:", self.selectorMe)

        mainLayout.addWidget(inputGroup)
        self.radio3pt.toggled.connect(self.onModeChanged)
        self.radio4pt.toggled.connect(self.onModeChanged)

        # --- SECTION 1: TẠO MSP VÀ MIRROR ---
        _, step1Layout = self._createSection(mainLayout, "1. Tạo MSP & Mặt phẳng đối xứng", collapsed=False)
        step1Hint = qt.QLabel("Tự động dựng mặt phẳng dọc giữa (MSP_Auto) và mô hình đối xứng qua MSP.")
        step1Hint.setWordWrap(True)
        step1Hint.setStyleSheet("color: #64748B; font-size: 11px;")
        step1Layout.addRow(step1Hint)
        self.btnStep1 = qt.QPushButton("Tạo MSP & Đối xứng")
        self._styleButton(self.btnStep1, "primary", "Tạo mặt phẳng đối xứng giữa (MSP_Auto) và mô hình đối xứng.", size="lg")
        step1Layout.addRow(self.btnStep1)

        # --- SECTION 2: ĐO KHOẢNG CÁCH, GÓC & MẶT PHẲNG ---
        _, measureLayout = self._createSection(mainLayout, "2. Đo khoảng cách, góc & mặt phẳng", collapsed=True)

        # Sub-group 2.1: Mặt phẳng chuẩn (2x2 Grid)
        refPlaneBox = qt.QGroupBox("Mặt phẳng tham chiếu nhanh")
        refPlaneGrid = qt.QGridLayout(refPlaneBox)
        refPlaneGrid.setSpacing(8)

        self.btnCreateFrankfort = qt.QPushButton("Frankfort Plane")
        self._styleButton(self.btnCreateFrankfort, "secondary")
        self.btnCreateFrankfort.clicked.connect(self.onCreateFrankfortPlane)

        self.btnCreateMfRnL = qt.QPushButton("MfR - MfL Plane")
        self._styleButton(self.btnCreateMfRnL, "secondary")
        self.btnCreateMfRnL.clicked.connect(self.onCreateMfRnLPlane)

        self.btnCreateOcclusal = qt.QPushButton("Occlusal Plane")
        self._styleButton(self.btnCreateOcclusal, "secondary")
        self.btnCreateOcclusal.clicked.connect(self.onCreateOcclusalPlane)

        self.btnCreateMandible = qt.QPushButton("Mandible Plane")
        self._styleButton(self.btnCreateMandible, "secondary")
        self.btnCreateMandible.clicked.connect(self.onCreateMandiblePlane)

        refPlaneGrid.addWidget(self.btnCreateFrankfort, 0, 0)
        refPlaneGrid.addWidget(self.btnCreateMfRnL, 0, 1)
        refPlaneGrid.addWidget(self.btnCreateOcclusal, 1, 0)
        refPlaneGrid.addWidget(self.btnCreateMandible, 1, 1)
        measureLayout.addRow(refPlaneBox)

        # Sub-group 2.2: Tạo mặt phẳng từ 3-4 điểm
        customPlaneBox = qt.QGroupBox("Tạo mặt phẳng từ 3 hoặc 4 điểm")
        customPlaneLayout = qt.QFormLayout(customPlaneBox)
        customPlaneLayout.setSpacing(7)
        self.customPlaneLabel = qt.QLabel("Chọn 3 điểm (hoặc 4 điểm để khớp SVD):")
        self.customPlaneLabel.setStyleSheet("color: #64748B; font-size: 11px;")
        customPlaneLayout.addRow(self.customPlaneLabel)

        self.planePoint1Selector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"], noneEnabled=True)
        self.planePoint2Selector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"], noneEnabled=True)
        self.planePoint3Selector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"], noneEnabled=True)
        self.planePoint4Selector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"], noneEnabled=True)
        customPlaneLayout.addRow("Điểm 1:", self.planePoint1Selector)
        customPlaneLayout.addRow("Điểm 2:", self.planePoint2Selector)
        customPlaneLayout.addRow("Điểm 3:", self.planePoint3Selector)
        customPlaneLayout.addRow("Điểm 4 (tùy chọn):", self.planePoint4Selector)

        self.btnCreateCustomPlane = qt.QPushButton("Tạo mặt phẳng (3–4 điểm)")
        self._styleButton(self.btnCreateCustomPlane, "secondary")
        self.btnCreateCustomPlane.clicked.connect(self.onCreatePlaneFromPoints)
        customPlaneLayout.addRow(self.btnCreateCustomPlane)
        measureLayout.addRow(customPlaneBox)

        # Sub-group 2.3: Tạo đường thẳng từ 2 điểm
        lineBox = qt.QGroupBox("Tạo đường thẳng từ 2 điểm")
        lineBoxLayout = qt.QFormLayout(lineBox)
        lineBoxLayout.setSpacing(7)
        self.linePoint1Selector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"])
        self.linePoint2Selector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"])
        lineBoxLayout.addRow("Điểm đầu:", self.linePoint1Selector)
        lineBoxLayout.addRow("Điểm cuối:", self.linePoint2Selector)

        self.btnCreateLine = qt.QPushButton("Tạo đường thẳng (2 điểm)")
        self._styleButton(self.btnCreateLine, "secondary")
        self.btnCreateLine.clicked.connect(self.onCreateLineFromPoints)
        lineBoxLayout.addRow(self.btnCreateLine)
        measureLayout.addRow(lineBox)

        # Sub-group 2.4: Đo khoảng cách & góc
        calcBox = qt.QGroupBox("Tính khoảng cách & góc")
        calcLayout = qt.QFormLayout(calcBox)
        calcLayout.setSpacing(7)

        self.pointASelector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"])
        self.pointBSelector = self._createNodeSelector(["vtkMRMLMarkupsFiducialNode"])
        self.planeSelector = self._createNodeSelector(["vtkMRMLMarkupsPlaneNode"], noneEnabled=True)
        self.plane2Selector = self._createNodeSelector(["vtkMRMLMarkupsPlaneNode"], noneEnabled=True)
        self.lineSelector = self._createNodeSelector(["vtkMRMLMarkupsLineNode"], noneEnabled=True)

        calcLayout.addRow("Điểm A:", self.pointASelector)
        calcLayout.addRow("Điểm B:", self.pointBSelector)
        calcLayout.addRow("Mặt phẳng A:", self.planeSelector)
        calcLayout.addRow("Mặt phẳng B:", self.plane2Selector)
        calcLayout.addRow("Đường thẳng:", self.lineSelector)

        self.btnStep2 = qt.QPushButton("Tính toán")
        self._styleButton(self.btnStep2, "primary")
        self.btnStep2.clicked.connect(self.onCalculate)
        calcLayout.addRow(self.btnStep2)

        resultFrame = qt.QFrame()
        resultFrame.setStyleSheet("""
            QFrame {
                background-color: #0F172A;
                border: 1px solid #1E293B;
                border-radius: 8px;
            }
        """)
        resultFrameLayout = qt.QVBoxLayout(resultFrame)
        resultFrameLayout.setContentsMargins(10, 8, 10, 8)
        resultFrameLayout.setSpacing(4)
        resultHeader = qt.QLabel("KẾT QUẢ ĐO ĐẠC")
        resultHeader.setStyleSheet("color: #94A3B8; font-size: 10px; font-weight: 700; letter-spacing: 0.6px; border: none;")
        self.resultLabel = qt.QLabel("Distance: — mm\nAngle: — °")
        self.resultLabel.setWordWrap(True)
        self.resultLabel.setStyleSheet(
            "font-family: Consolas, 'Courier New', monospace; font-weight: 600; font-size: 12.5px; color: #E0F2FE; border: none;"
        )
        resultFrameLayout.addWidget(resultHeader)
        resultFrameLayout.addWidget(self.resultLabel)
        calcLayout.addRow(resultFrame)
        measureLayout.addRow(calcBox)

        # --- SECTION 3: GENIOPLASTY (TRƯỢT CẰM) ---
        _, genioFormLayout = self._createSection(mainLayout, "3. Genioplasty (Trượt cằm trước)", collapsed=False)

        self.lCutCurveSelector = slicer.qMRMLNodeComboBox()
        self.lCutCurveSelector.nodeTypes = ["vtkMRMLMarkupsCurveNode", "vtkMRMLMarkupsLineNode"]
        self.lCutCurveSelector.setMRMLScene(slicer.mrmlScene)
        self.lCutCurveSelector.addEnabled = True
        self.lCutCurveSelector.renameEnabled = True
        self.lCutCurveSelector.setToolTip("Chọn đường xác định vị trí L-cut.")
        genioFormLayout.addRow("Đường cắt L (Curve/Line):", self.lCutCurveSelector)

        genioBtnRow = qt.QHBoxLayout()
        genioBtnRow.setSpacing(8)
        self.btnMirrorLCut = qt.QPushButton("B3.1: Đối xứng L-cut")
        self._styleButton(self.btnMirrorLCut, "secondary", "Tạo đường L_Mirror đối xứng qua MSP (R → L).")
        self.btnInitGenio = qt.QPushButton("B3.2: Tạo mặt phẳng cắt")
        self._styleButton(self.btnInitGenio, "secondary", "Tạo mặt phẳng Genio_Cut_Plane từ đường L.")
        genioBtnRow.addWidget(self.btnMirrorLCut)
        genioBtnRow.addWidget(self.btnInitGenio)
        genioFormLayout.addRow(genioBtnRow)

        self.btnExecGenio = qt.QPushButton("B3.3: Cắt & Trượt cằm")
        self._styleButton(self.btnExecGenio, "primary", "Thực hiện cắt cằm trên xương hàm gốc.", size="lg")
        genioFormLayout.addRow(self.btnExecGenio)

        genioLabel = qt.QLabel("💡 Sau khi cắt, kéo Widget trong 3D View để trượt xương. Điểm Me sẽ tự động di chuyển theo mảnh cằm.")
        genioLabel.setWordWrap(True)
        genioLabel.setStyleSheet("""
            QLabel {
                background-color: #FFFBEB;
                color: #78350F;
                border: 1px solid #FDE68A;
                border-left: 4px solid #F59E0B;
                border-radius: 6px;
                padding: 8px 10px;
                font-size: 11px;
            }
        """)
        genioFormLayout.addRow(genioLabel)

        # --- SECTION 4: TÍNH TOÁN GO (SAU KHI TRƯỢT CẰM) ---
        _, paramLayout = self._createSection(mainLayout, "4. Tính toán Go (Dựa trên Me mới)", collapsed=False)

        self.angleSlider = ctk.ctkSliderWidget()
        self.angleSlider.singleStep = 1.0
        self.angleSlider.minimum = 90.0
        self.angleSlider.maximum = 160.0
        self.angleSlider.value = 127.0
        self.angleSlider.suffix = " °"
        paramLayout.addRow("Góc hàm mục tiêu:", self.angleSlider)

        self.btnStep3 = qt.QPushButton("Tính điểm Go mới")
        self._styleButton(self.btnStep3, "primary", "Tính toán lại điểm Gonion (GoR, GoL) theo góc hàm mục tiêu.", size="lg")
        paramLayout.addRow(self.btnStep3)

        # --- SECTION 5: V-LINE CUT ---
        _, actionsFormLayout = self._createSection(mainLayout, "5. Cắt V-Line (Gọt hàm)", collapsed=False)

        self.curveSelector = slicer.qMRMLNodeComboBox()
        self.curveSelector.nodeTypes = ["vtkMRMLMarkupsCurveNode"]
        self.curveSelector.setMRMLScene(slicer.mrmlScene)
        self.curveSelector.setToolTip("Chọn đường cong cắt xương OC.")
        actionsFormLayout.addRow("Đường cong (OC):", self.curveSelector)

        self.btnOCMirror = qt.QPushButton("Tạo OC Mirror (Đối xứng OC)")
        self._styleButton(self.btnOCMirror, "secondary", "Tạo đường OC_Mirror đối xứng qua MSP.")
        actionsFormLayout.addRow(self.btnOCMirror)

        self.yawSlider = ctk.ctkSliderWidget()
        self.yawSlider.singleStep = 1.0
        self.yawSlider.minimum = -180.0
        self.yawSlider.maximum = 180.0
        self.yawSlider.value = 45.0
        self.yawSlider.suffix = " °"
        actionsFormLayout.addRow("Góc nghiêng cắt (Yaw):", self.yawSlider)

        self.btnStep4 = qt.QPushButton("Tạo mặt cắt & Cắt xương")
        self._styleButton(self.btnStep4, "primary", "Dựng mặt cắt Bishop Frame và tách mảnh xương hàm.", size="lg")
        actionsFormLayout.addRow(self.btnStep4)

        # --- SECTION 6: GUIDE & EXPORT STL ---
        _, exportFormLayout = self._createSection(mainLayout, "6. Tạo máng (Guide) & Xuất STL", collapsed=False)

        guideParamsLayout = qt.QHBoxLayout()
        guideParamsLayout.setSpacing(10)

        self.clearanceSpinBox = qt.QDoubleSpinBox()
        self.clearanceSpinBox.setMinimum(0.0)
        self.clearanceSpinBox.setMaximum(10.0)
        self.clearanceSpinBox.setSingleStep(0.1)
        self.clearanceSpinBox.setValue(0.2)
        self.clearanceSpinBox.setSuffix(" mm")

        self.shellSpinBox = qt.QDoubleSpinBox()
        self.shellSpinBox.setMinimum(0.0)
        self.shellSpinBox.setMaximum(10.0)
        self.shellSpinBox.setSingleStep(0.1)
        self.shellSpinBox.setValue(2.0)
        self.shellSpinBox.setSuffix(" mm")

        clearanceLbl = qt.QLabel("Clearance:")
        clearanceLbl.setStyleSheet("font-weight: 600; color: #475569;")
        shellLbl = qt.QLabel("Shell:")
        shellLbl.setStyleSheet("font-weight: 600; color: #475569;")
        guideParamsLayout.addWidget(clearanceLbl)
        guideParamsLayout.addWidget(self.clearanceSpinBox, 1)
        guideParamsLayout.addWidget(shellLbl)
        guideParamsLayout.addWidget(self.shellSpinBox, 1)
        exportFormLayout.addRow("Thông số máng:", guideParamsLayout)

        guideBtnRow = qt.QHBoxLayout()
        guideBtnRow.setSpacing(8)
        self.btnStep5 = qt.QPushButton("Tạo máng (Guide)")
        self._styleButton(self.btnStep5, "accent", "Tạo máng hướng dẫn phẫu thuật ôm xương.", size="lg")
        self.btnStep6 = qt.QPushButton("Xuất STL")
        self._styleButton(self.btnStep6, "success", "Xuất các mảnh xương và máng hướng dẫn ra file STL.", size="lg")
        guideBtnRow.addWidget(self.btnStep5)
        guideBtnRow.addWidget(self.btnStep6)
        exportFormLayout.addRow(guideBtnRow)

        # --- SECTION 7: EXPORT REPORT ---
        _, reportFormLayout = self._createSection(mainLayout, "7. Xuất báo cáo kết quả", collapsed=True)

        self.patientNameEntry = qt.QLineEdit()
        self.patientNameEntry.placeholderText = "Nhập tên bệnh nhân..."
        reportFormLayout.addRow("Tên bệnh nhân:", self.patientNameEntry)

        self.patientIdEntry = qt.QLineEdit()
        self.patientIdEntry.placeholderText = "Nhập mã số (ID)..."
        reportFormLayout.addRow("Mã số:", self.patientIdEntry)

        self.notesEntry = qt.QTextEdit()
        self.notesEntry.placeholderText = "Nhập ghi chú thêm nếu có..."
        self.notesEntry.setMaximumHeight(68)
        reportFormLayout.addRow("Ghi chú:", self.notesEntry)

        self.btnStep7 = qt.QPushButton("Xuất XLSX Report")
        self._styleButton(self.btnStep7, "success", "Xuất bảng thông số đo đạc và ghi chú ra file Excel (.xlsx).", size="lg")
        self.btnStep7.clicked.connect(self.onExportXLSX)
        reportFormLayout.addRow(self.btnStep7)

        # --- Connect signals (mỗi nút chỉ kết nối 1 lần) ---
        self.btnStep1.clicked.connect(self.onStep1)
        self.btnMirrorLCut.clicked.connect(self.onMirrorLCut)
        self.btnInitGenio.clicked.connect(self.onInitGenio)
        self.btnExecGenio.clicked.connect(self.onExecGenio)
        self.btnStep3.clicked.connect(self.onStep3)
        self.btnOCMirror.clicked.connect(self.onOCMirror)
        self.btnStep4.clicked.connect(self.onStep4)
        self.btnStep5.clicked.connect(self.onStep5)
        self.btnStep6.clicked.connect(self.onStep6)

        self.layout.addStretch(1)


    def getPointToPlaneDistance(self, pointNodeName, planeNodeName):
        import numpy as np
        import slicer

        try:
            pointNode = slicer.util.getNode(pointNodeName)
            planeNode = slicer.util.getNode(planeNodeName)
        except:
            return None

        if pointNode.GetNumberOfControlPoints() == 0:
            return None

        # Lấy tọa độ điểm
        P = np.array(pointNode.GetNthControlPointPosition(0))

        # Lấy origin và normal của plane
        origin = np.array(planeNode.GetOrigin())
        normal = np.array(planeNode.GetNormal())

        norm_length = np.linalg.norm(normal)
        if norm_length == 0:
            return None

        # Khoảng cách có dấu
        distance = np.dot(normal, P - origin) / norm_length

        return round(distance, 2)


    def getDistance(self, nodeName1, nodeName2):

        try:
            node1 = slicer.util.getNode(nodeName1)
            node2 = slicer.util.getNode(nodeName2)
        except:
            print("Node not found:", nodeName1, nodeName2)
            return None

        if node1.GetNumberOfControlPoints() == 0:
            print(nodeName1, "has no control points")
            return None

        if node2.GetNumberOfControlPoints() == 0:
            print(nodeName2, "has no control points")
            return None

        p1 = np.array(node1.GetNthControlPointPosition(0))
        p2 = np.array(node2.GetNthControlPointPosition(0))

        return round(np.linalg.norm(p1 - p2), 2)



    def calculatePatientMetrics(self):
        """
        Hàm này tập trung vào tính toán các chỉ số từ Landmark hoặc Model.
        Trả về một dictionary chứa kết quả.
        """
        results = {}
        
        # Giả sử bạn đã có các biến/hàm tính toán khoảng cách
        # Ví dụ: d_right = self.getDistance("Go_R", "MSP")
        
        results["1.1"] = round(self.getDistance("N'", "Me'") / self.getDistance("ZyR'", "ZyL'"), 2)
        results["1.2"] = round(self.getDistance("N", "Me") / self.getDistance("ZyR'", "ZyL"), 2)


        results["2.1"] = round(self.getDistance("GoR'", "GoL'") / self.getDistance("ZyR'", "ZyL'"), 2)
        results["2.2"] = round(self.getDistance("GoR", "GoL") / self.getDistance("ZyR", "ZyL"), 2)

        results["3.1"] = abs(self.getPointToPlaneDistance("GoR'", "MSP_Auto"))
        results["3.2"] = abs(self.getPointToPlaneDistance("GoL'", "MSP_Auto")  )
        results["3.3"] = abs(self.getPointToPlaneDistance("GoR'", "MSP_Auto")) - abs(self.getPointToPlaneDistance("GoL'", "MSP_Auto"))

        results["3.4"] = abs(self.getPointToPlaneDistance("GoR", "MSP_Auto"))
        results["3.5"] = abs(self.getPointToPlaneDistance("GoL", "MSP_Auto"))
        results["3.6"] = abs(self.getPointToPlaneDistance("GoR", "MSP_Auto")) - abs(self.getPointToPlaneDistance("GoL", "MSP_Auto"))

        results["3.7"] = round(self.getPointToPlaneDistance("Me", "MSP_Auto"), 2)

        results["3.8"] = round(self.getDistance("PMfR", "PMfL"), 2)
        results["3.9"] = round(self.getDistance("PMfR'", "PMfL'"), 2)
        results["3.10"] = round(self.getDistance("PMfR", "PMfL") / self.getDistance("GoR", "GoL"), 2)

        results["3.11"] = round(self.getDistance("CoR", "GoR"), 1)
        results["3.12"] = round(self.getDistance("CoL", "GoL"), 1)
        results["3.13"] = round(self.getDistance("Me", "GoR"), 1)
        results["3.14"] = round(self.getDistance("Me", "GoL"), 1)
        results["3.15"] = round(self.getDistance("ObiR", "GoR"), 1)
        results["3.16"] = round(self.getDistance("ObiL", "GoL"), 1)


        results["3.17"] = round(self.measure_distance_to_canal("GoR", "Mandibular canal"), 2)
        results["3.18"] = round(self.measure_distance_to_canal("GoL", "Mandibular canal"), 2)

        results["3.19"] = round(self.measure_curve_to_canal("OC"), 2)
        results["3.20"] = round(self.measure_curve_to_canal("OC_Mirror"), 2)
        results["3.21"] = round(self.angle_between_planes(slicer.util.getNode("Frankfort"), slicer.util.getNode("Mandible Plane")), 2)

        results["4.1"] = round(slicer.util.getNode("Angle_CoR_GoR_N_Me").GetAngleDegrees(), 2)
        results["4.2"] = round(self.getDistance("CoR", "GoR_N"), 2)
        results["4.3"] = round(self.getDistance("GoR_N", "Me"), 2)
        results["4.4"] = round(slicer.util.getNode("Angle_CoL_GoL_N_Me").GetAngleDegrees(), 2)
        results["4.5"] = round(self.getDistance("CoL", "GoL_N"), 2)
        results["4.6"] = round(self.getDistance("GoL_N", "Me"), 2)
        results["4.7"] = round(slicer.util.getNode("Angle_CoR_GoR_Me").GetAngleDegrees(), 2)
        results["4.8"] = round(slicer.util.getNode("Angle_CoL_GoL_Me").GetAngleDegrees(), 2)
        return results


    def onExportXLSX(self):
        try:
            import pandas as pd
            import datetime
            import qt
            import xlsxwriter
        except ImportError:
            import slicer
            slicer.util.pip_install("pandas openpyxl xlsxwriter")
            import pandas as pd
            import xlsxwriter

        # 1. Thu thập dữ liệu
        name = self.patientNameEntry.text
        patient_id = self.patientIdEntry.text
        notes = self.notesEntry.toPlainText()
        metrics = self.calculatePatientMetrics()

        default_name = f"BaoCao_{patient_id}_{datetime.datetime.now().strftime('%Y%m%d')}.xlsx"
        filePath = qt.QFileDialog.getSaveFileName(None, "Lưu báo cáo", default_name, "*.xlsx")

        if filePath:
            try:
                workbook = xlsxwriter.Workbook(filePath)
                worksheet = workbook.add_worksheet('BaoCao')

                # --- THIẾT LẬP ĐỊNH DẠNG (FORMAT) ---
                # Header chính (Xanh đậm)
                header_fmt = workbook.add_format({'bold': True, 'bg_color': '#1F4E78', 'font_color': 'white', 'border': 1, 'align': 'center'})
                
                # Section chính (Xanh nhạt) - THÔNG TIN BỆNH NHÂN / CHỈ SỐ ĐO ĐẠC
                section_fmt = workbook.add_format({'bold': True, 'bg_color': '#DDEBF7', 'border': 1, 'align': 'center'})
                
                # Sub-header (Màu hồng) - Các mục số 1, 2, 3
                sub_header_fmt = workbook.add_format({'bold': True, 'bg_color': '#FCE4D6', 'font_color': '#C00000', 'border': 1})
                
                # Sub-section (Màu vàng) - 4.1 Góc hàm phải/trái
                sub_section_fmt = workbook.add_format({'bold': True, 'bg_color': '#FFF2CC', 'font_color': '#D6A300', 'border': 1})
                
                # Ô dữ liệu bình thường
                cell_fmt = workbook.add_format({'border': 1, 'valign': 'vcenter'})

                # 2. Cấu trúc dữ liệu (Mỗi tuple: [Dữ liệu], Loại Format)
                # Ta dùng list các tuple để dễ quản lý màu sắc từng dòng
                data_structure = [
                    (["Hạng mục", "Nội dung", "Ghi chú"], header_fmt),
                    (["THÔNG TIN BỆNH NHÂN", "", ""], section_fmt),
                    (["Họ tên", name, ""], cell_fmt),
                    (["Mã ID", patient_id, ""], cell_fmt),
                    (["Ghi chú", notes, ""], cell_fmt),
                    (["", "", ""], None), # Dòng trống
                    (["CHỈ SỐ ĐO ĐẠC", "", ""], section_fmt),

                    (["1.Tỉ lệ khuôn mặt mô mềm và mô xương:", "", ""], sub_header_fmt),
                    (["FI'", metrics.get("1.1", "N/A"), "N-Me'/ ZyR-ZyL'"], cell_fmt),
                    (["FI", metrics.get("1.2", "N/A"), "N-Me/ZyR-ZyL"], cell_fmt),

                    (["2. Tỉ lệ độ rộng góc hàm/ gò má:", "", ""], sub_header_fmt),
                    (["GZI'", metrics.get("2.1", "N/A"), "GoR'-GoL'/ZyR'-ZyL'"], cell_fmt),
                    (["GZI", metrics.get("2.2", "N/A"),  "GoR-GoL/ZyR-ZyL"], cell_fmt),

                    (["3.Khoảng cách từ góc hàm đến mặt phẳng dọc giữa:", "", ""], sub_header_fmt),
                    (["GoR'-MSP", metrics.get("3.1", "N/A"), ""], cell_fmt),
                    (["GoL'- MSP", metrics.get("3.2", "N/A"), ""], cell_fmt),
                    (["Độ lệch", metrics.get("3.3", "N/A"), "|GoR'-MSP| - |GoL'-MSP|"], cell_fmt),
                    (["GoR-MSP", metrics.get("3.4", "N/A"), ""], cell_fmt),
                    (["GoL- MSP", metrics.get("3.5", "N/A"), ""], cell_fmt),
                    (["Độ lệch", metrics.get("3.6", "N/A"), "|GoR-MSP| - |GoL-MSP|"], cell_fmt),
                    (["Me-MSP", metrics.get("3.7", "N/A"), ""], cell_fmt),
                    (["Độ rộng của cằm mô xương", metrics.get("3.8", "N/A"), "PMFR-PMFL"], cell_fmt),
                    (["Độ rộng của cằm mô mềm", metrics.get("3.9", "N/A"), "PMFR'-PMFL'"], cell_fmt),
                    (["Tỉ lệ MTR", metrics.get("3.10", "N/A"), "PMFR-PMFL / (GoR-GoL)"], cell_fmt),
                    (["3.1. Chiều dài ngành đứng XHD phải:", "", ""], sub_section_fmt),
                    (["CoR-GoR", metrics.get("3.11", "N/A"), ""], cell_fmt),
                    (["3.2. Chiều dài ngành đứng XHD trái:", "", ""], sub_section_fmt),
                    (["CoL-GoL", metrics.get("3.12", "N/A"), ""], cell_fmt),
                    (["Ngành ngang phải", metrics.get("3.13", "N/A"), ""], cell_fmt),
                    (["Ngành ngang trái", metrics.get("3.14", "N/A"), ""], cell_fmt),
                    (["3.3. Khoảng cách từ dái tai đến góc hàm:", "", ""], sub_section_fmt),
                    (["ObiR-GoR", metrics.get("3.15", "N/A"), ""], cell_fmt),
                    (["ObiL-GoL", metrics.get("3.16", "N/A"), ""], cell_fmt),
                    (["3.4. Khoảng cách từ góc hàm đến dây thần kinh", "", ""], sub_section_fmt),
                    (["GoR-Canal", metrics.get("3.17", "N/A"), ""], cell_fmt),
                    (["GoL-Canal", metrics.get("3.18", "N/A"), ""], cell_fmt),
                    (["3.5. Khoảng cách ngắn nhất", "", ""], sub_section_fmt),
                    (["OC-Canal", metrics.get("3.19", "N/A"), ""], cell_fmt),
                    (["OC_Mirror-Canal", metrics.get("3.20", "N/A"), ""], cell_fmt),
                     (["Góc", "", ""], sub_section_fmt),
                    (["Frankfort-Mandible", metrics.get("3.21", "N/A"), ""], cell_fmt),

                    (["4.Kế hoạch phẫu thuật:", "", ""], sub_header_fmt),
                    (["4.1. Hàm phải", "", ""], sub_section_fmt),
                    (["gCoR-GoR-Me", metrics.get("4.7", "N/A"), ""], cell_fmt),
                    (["gCoR-GoR_N-Me", metrics.get("4.1", "N/A"), ""], cell_fmt),
                    (["CoR-GoR_N", metrics.get("4.2", "N/A"), ""], cell_fmt),
                    (["GoR_N-Me", metrics.get("4.3", "N/A"), ""], cell_fmt),
                    (["4.2. Hàm trái", "", ""], sub_section_fmt),
                    (["gCoL-GoL-Me", metrics.get("4.8", "N/A"), ""], cell_fmt),
                    (["gCoL-GoL_N-Me", metrics.get("4.4", "N/A"), ""], cell_fmt),
                    (["CoL-GoL_N", metrics.get("4.5", "N/A"), ""], cell_fmt),
                    (["GoL_N-Me", metrics.get("4.6", "N/A"), ""], cell_fmt),
                ]

                # 3. Định dạng độ rộng cột
                worksheet.set_column('A:A', 45)
                worksheet.set_column('B:B', 35)
                worksheet.set_column('C:C', 35)

                # 4. Ghi dữ liệu và Gộp ô (Merge cells) cho các thanh tiêu đề
                for row_num, (row_data, fmt) in enumerate(data_structure):
                    if fmt in [section_fmt, sub_header_fmt, sub_section_fmt] and row_data[1] == "":
                        # Gộp 3 cột lại cho tiêu đề mục
                        worksheet.merge_range(row_num, 0, row_num, 2, row_data[0], fmt)
                    else:
                        for col_num, cell_value in enumerate(row_data):
                            if fmt:
                                worksheet.write(row_num, col_num, cell_value, fmt)
                            else:
                                worksheet.write(row_num, col_num, cell_value)

                workbook.close()
                qt.QMessageBox.information(None, "Thành công", "Báo cáo đã được lưu!")

            except Exception as e:
                qt.QMessageBox.critical(None, "Lỗi", f"Lỗi xuất file: {str(e)}")

    def get_pos(self, node):
        if not node or node.GetNumberOfControlPoints() == 0: return None
        pos = [0, 0, 0]
        # Hàm này lấy World Position, tức là nếu Node bị Transform, nó sẽ lấy toạ độ sau khi dịch chuyển
        node.GetNthControlPointPositionWorld(0, pos)
        return np.array(pos)
    
    def measure_curve_to_canal(self,curve_name, canal_model_name='Mandibular canal', safety_threshold=2.0):
        """
        Tính khoảng cách ngắn nhất từ các điểm trên một đường cong (Curve) đến bề mặt Model.
        """
        try:
            # 1. Lấy Nodes
            curve_node = slicer.mrmlScene.GetFirstNodeByName(curve_name)
            canal_node = slicer.mrmlScene.GetFirstNodeByName(canal_model_name)

            if not curve_node or not canal_node:
                print(f"[-] Lỗi: Không tìm thấy '{curve_name}' hoặc '{canal_model_name}'")
                return None

            # 2. Lấy tập hợp điểm đã nội suy trên đường cong (Sampled points)
            curve_points = curve_node.GetCurvePointsWorld()
            num_points = curve_points.GetNumberOfPoints()

            if num_points == 0:
                print(f"[-] Lỗi: Đường cong '{curve_name}' không có dữ liệu điểm.")
                return None

            # 3. Thiết lập bộ lọc tìm điểm gần nhất trên Mesh
            poly_data = canal_node.GetPolyData()
            dist_filter = vtk.vtkImplicitPolyDataDistance()
            dist_filter.SetInput(poly_data)

            min_overall_dist = float('inf')
            best_point_on_curve = [0, 0, 0]
            best_point_on_canal = [0, 0, 0]

            # 4. Duyệt qua tất cả các điểm trên đường cong để tìm cặp điểm gần nhau nhất
            for i in range(num_points):
                p_curve = [0.0, 0.0, 0.0]
                curve_points.GetPoint(i, p_curve)
                
                # Tính khoảng cách từ điểm hiện tại trên Curve đến Mesh
                closest_p_canal = [0.0, 0.0, 0.0]
                d = abs(dist_filter.EvaluateFunction(p_curve))
                
                if d < min_overall_dist:
                    min_overall_dist = d
                    best_point_on_curve = np.array(p_curve)
                    dist_filter.EvaluateGradient(p_curve, closest_p_canal)
                    best_point_on_canal = np.array(closest_p_canal)

            # 5. Hiển thị kết quả
            status = "NGUY HIỂM" if min_overall_dist < safety_threshold else "AN TOÀN"
            print(f"[{status}] Khoảng cách ngắn nhất {curve_name} -> Canal: {min_overall_dist:.2f} mm")

            # 6. Vẽ đường line kết nối tại vị trí ngắn nhất đó
            line_name = f"Shortest_{curve_name}_To_Canal"
            old_line = slicer.mrmlScene.GetFirstNodeByName(line_name)
            if old_line:
                slicer.mrmlScene.RemoveNode(old_line)

            line_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode", line_name)
            line_node.AddControlPoint(best_point_on_curve)
            line_node.AddControlPoint(best_point_on_canal)
            
            line_node.CreateDefaultDisplayNodes()
            disp = line_node.GetDisplayNode()
            color = (1, 0, 0) if min_overall_dist < safety_threshold else (1, 0.5, 0) # Cam nếu an toàn
            disp.SetSelectedColor(color)
            disp.SetColor(color)

            return min_overall_dist

        except Exception as e:
            print(f"[!] Lỗi khi xử lý đường {curve_name}: {str(e)}")
            return None
    

    def measure_distance_to_canal(self,landmark_name, canal_model_name='Mandibular canal', safety_threshold=2.0):
        try:
            # 1. Lấy Nodes
            landmark_node = slicer.mrmlScene.GetFirstNodeByName(landmark_name)
            canal_node = slicer.mrmlScene.GetFirstNodeByName(canal_model_name)

            if not landmark_node or not canal_node:
                print(f"[-] Lỗi: Không tìm thấy '{landmark_name}' hoặc '{canal_model_name}'")
                return None

            # 2. Lấy tọa độ Landmark (Point 0)
            pos = [0.0, 0.0, 0.0]
            landmark_node.GetNthControlPointPositionWorld(0, pos)
            pos_np = np.array(pos)

            # 3. Thuật toán tìm điểm gần nhất trên Mesh
            poly_data = canal_node.GetPolyData()
            dist_filter = vtk.vtkImplicitPolyDataDistance()
            dist_filter.SetInput(poly_data)
            
            closest_p = [0.0, 0.0, 0.0]
            raw_dist = dist_filter.EvaluateFunction(pos)
            dist_filter.EvaluateGradient(pos, closest_p)
            abs_dist = abs(raw_dist)

            # 4. Hiển thị kết quả lên Console
            status = "NGUY HIỂM" if abs_dist < safety_threshold else "AN TOÀN"
            print(f"[{status}] {landmark_name} -> {canal_model_name}: {abs_dist:.2f} mm")

            # 5. Vẽ thước đo (Line) trong không gian 3D
            line_name = f"Dist_{landmark_name}_To_Canal"
            old_line = slicer.mrmlScene.GetFirstNodeByName(line_name)
            if old_line:
                slicer.mrmlScene.RemoveNode(old_line)

            line_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode", line_name)
            line_node.AddControlPoint(pos_np)
            line_node.AddControlPoint(closest_p)
            
            # 6. Định dạng hiển thị
            line_node.CreateDefaultDisplayNodes()
            disp = line_node.GetDisplayNode()
            color = (1, 0, 0) if abs_dist < safety_threshold else (0, 1, 0) # Đỏ nếu gần, Xanh nếu xa
            disp.SetSelectedColor(color)
            disp.SetColor(color)
            disp.SetPointLabelsVisibility(False) # Ẩn nhãn điểm cho đỡ rối
            
            return abs_dist

        except Exception as e:
            print(f"[!] Lỗi hệ thống khi xử lý {landmark_name}: {str(e)}")
            return None
    

    def onCreateLineFromPoints(self):
        p1Node = self.linePoint1Selector.currentNode()
        p2Node = self.linePoint2Selector.currentNode()

        if not p1Node or not p2Node:
            slicer.util.errorDisplay("Please select both points to create a line.")
            return

        if p1Node.GetNumberOfControlPoints() == 0 or p2Node.GetNumberOfControlPoints() == 0:
            slicer.util.errorDisplay("Selected fiducials must have at least one control point.")
            return

        # Get coordinates
        p1 = [0.0, 0.0, 0.0]
        p2 = [0.0, 0.0, 0.0]
        p1Node.GetNthControlPointPositionWorld(0, p1)
        p2Node.GetNthControlPointPositionWorld(0, p2)

        # Create Line node
        lineNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsLineNode", "P1nP2")
        lineNode.AddControlPointWorld(p1)
        lineNode.AddControlPointWorld(p2)

        # Optional: select it automatically
        self.lineSelector.setCurrentNode(lineNode)


    def fit_plane_svd(self, points):
        pts = np.array(points); c = np.mean(pts, axis=0)
        _, _, vh = np.linalg.svd(pts - c)
        return c, vh[2, :]

    def onCreateMandiblePlane(self):
        try:
            try:
                planeNode = slicer.util.getNode("Mandible Plane")
            except:
                planeNode = slicer.mrmlScene.AddNewNodeByClass(
                    "vtkMRMLMarkupsPlaneNode", "Mandible Plane"
                )

            # Lấy các landmark (đúng tên node)
            pGoR_node = slicer.util.getNode('GoR')
            pGoL_node = slicer.util.getNode('GoL')
            pMe_node = slicer.util.getNode('Me')

            # Lấy tọa độ (dùng hàm có sẵn của bạn)
            pGoR = self.get_pos(pGoR_node)
            pGoL = self.get_pos(pGoL_node)
            pMe = self.get_pos(pMe_node)

            # Fit plane (dùng logic có sẵn)
            origin, normal = self.plane_from_three_points(pGoR, pGoL, pMe)

            # Cập nhật Plane
            planeNode.SetOriginWorld(origin)
            planeNode.SetNormalWorld(normal)
            planeNode.SetDisplayVisibility(True)

            # Cập nhật UI
            if self.planeSelector:
                self.planeSelector.setCurrentNode(planeNode)
        except Exception as e:
            slicer.util.errorDisplay(f"Lỗi: Không tìm thấy đủ các điểm mốc (GoR, GoL, Me). Chi tiết: {e}")
        




    def onCreateOcclusalPlane(self):
        try:
            # 1. Lấy hoặc tạo Plane Node
            try:
                planeNode = slicer.util.getNode("Occlusal Plane")
            except:
                planeNode = slicer.mrmlScene.AddNewNodeByClass(
                    "vtkMRMLMarkupsPlaneNode", "Occlusal Plane"
                )

            # 2. Lấy tọa độ các mốc (Landmarks)
            # Lưu ý: Nên dùng try-except riêng ở đây để báo lỗi nếu thiếu 1 trong các răng
            pU1L = self.get_pos(slicer.util.getNode('U1L'))
            pU1R = self.get_pos(slicer.util.getNode('U1R'))
            pU6R = self.get_pos(slicer.util.getNode('U6R'))
            pU6L = self.get_pos(slicer.util.getNode('U6L'))

            # 3. Tính toán hình học
            # Trung điểm răng cửa: M = (U1 + L1) / 2
            pIncisorMidpoint = (pU1L + pU1R) / 2.0

            # Fit plane qua 3 điểm: Trung điểm răng cửa và 2 răng hàm 6
            origin, normal = self.plane_from_three_points(pIncisorMidpoint, pU6R, pU6L)

            # 4. Cập nhật Plane
            # Chuyển numpy array về list nếu cần thiết
            planeNode.SetOriginWorld(origin)
            planeNode.SetNormalWorld(normal)
            planeNode.SetDisplayVisibility(True)

            # 5. Cập nhật UI
            if self.planeSelector:
                self.planeSelector.setCurrentNode(planeNode)

            slicer.util.showStatusMessage("Occlusal plane created successfully.")

        except Exception as e:
            slicer.util.errorDisplay(f"Lỗi: Không tìm thấy đủ các điểm mốc (U1, L1, U6R, U6L). Chi tiết: {e}")



    def angle_between_planes(self,planeA, planeB):
        

        nA = np.array(planeA.GetNormalWorld())
        nB = np.array(planeB.GetNormalWorld())

        nA = nA / np.linalg.norm(nA)
        nB = nB / np.linalg.norm(nB)

        cos_val = abs(np.dot(nA, nB))
        cos_val = np.clip(cos_val, -1.0, 1.0)

        angle = np.degrees(np.arccos(cos_val))
        return min(angle, 180 - angle)


    def onCreateMfRnLPlane(self):
        configs = [
            ("MfR", "MfR_Plane", [1, 0, 0]), # Màu đỏ
            ("MfL", "MfL_Plane", [0, 0, 1])  # Màu xanh dương
        ]
        try:
            # 2. Lấy node tham chiếu gốc
            msp_node = slicer.util.getNode("MSP_Auto")
            
            # Lấy vector pháp tuyến của MSP_Auto
            ref_normal = [0, 0, 0]
            msp_node.GetNormal(ref_normal)
            
            new_normal = [ref_normal[1], -ref_normal[0], ref_normal[2]]

            for point_name, plane_name, color in configs:
                # 3. Lấy node điểm (MfR/MfL)
                try:
                    point_node = slicer.util.getNode(point_name)
                except slicer.util.MRMLNodeNotFoundException:
                    print(f"Bỏ qua: Không tìm thấy node điểm {point_name}")
                    continue

                # 4. Lấy tọa độ điểm
                pos = [0, 0, 0]
                point_node.GetNthControlPointPosition(0, pos)
                plane_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode", plane_name)
                plane_node.SetOrigin(pos)
                plane_node.SetNormal(new_normal)
                plane_node.SetSize(100.0, 100.0) # Có thể điều chỉnh kích thước tùy ý

                # 7. Thiết lập hiển thị
                plane_node.CreateDefaultDisplayNodes()
                disp_node = plane_node.GetDisplayNode()
                if disp_node:
                    disp_node.SetSelectedColor(color)
                    disp_node.SetOpacity(0.5)
                    disp_node.SetVisibility(True)
            print("Hoàn thành: Đã tạo/cập nhật MfR_Plane và MfL_Plane.")
        except slicer.util.MRMLNodeNotFoundException:
            print("Lỗi: Cần có node 'MSP_Auto' để làm tham chiếu vuông góc.")
        except Exception as e:
            print(f"Lỗi không xác định: {str(e)}")
        
    def onCreateFrankfortPlane(self):

        try:
            planeNode = slicer.util.getNode("Frankfort")
        except:
            planeNode = slicer.mrmlScene.AddNewNodeByClass(
                "vtkMRMLMarkupsPlaneNode", "Frankfort"
            )

        # Lấy các landmark (đúng tên node)
        pPoL_node = slicer.util.getNode('PoL')
        pPoR_node = slicer.util.getNode('PoR')
        pOrL_node = slicer.util.getNode('OrL')
        pOrR_node = slicer.util.getNode('OrR')

        # Lấy tọa độ (dùng hàm có sẵn của bạn)
        pPoL = self.get_pos(pPoL_node)
        pPoR = self.get_pos(pPoR_node)
        pOrL = self.get_pos(pOrL_node)
        pOrR = self.get_pos(pOrR_node)

        # Fit plane (dùng logic có sẵn)
        origin, normal = self.fit_plane_svd([pPoL, pPoR, pOrL, pOrR])

        # Gán cho Markups Plane
        planeNode.SetOriginWorld(origin.tolist())
        planeNode.SetNormalWorld(normal.tolist())
        planeNode.SetDisplayVisibility(True)

        # Auto select trong GUI
        self.planeSelector.setCurrentNode(planeNode)

        slicer.util.infoDisplay("Frankfort plane created from PoL, PoR, OrL, OrR")

    def onCalculate(self):
        pointA = self.pointASelector.currentNode()
        pointB = self.pointBSelector.currentNode()
        lineA = self.lineSelector.currentNode()
        planeA = self.planeSelector.currentNode()
        planeB = self.plane2Selector.currentNode()

        if not planeA or not planeB:
            slicer.util.errorDisplay("Please select Plane A and Plane B")
            return

        resultText = ""

        # ================== NORMALS ==================
        nA = np.array(planeA.GetNormalWorld())
        nB = np.array(planeB.GetNormalWorld())
        nA = nA / np.linalg.norm(nA)
        nB = nB / np.linalg.norm(nB)

        oA = np.array(planeA.GetOriginWorld())
        oB = np.array(planeB.GetOriginWorld())

        # ================== PLANE – PLANE ==================
        cosPP = abs(np.dot(nA, nB))
        cosPP = np.clip(cosPP, -1.0, 1.0)
        anglePA_PB = np.degrees(np.arccos(cosPP))
        anglePA_PB = min(anglePA_PB, 180 - anglePA_PB)

        resultText += f"Góc Plane A – Plane B: {anglePA_PB:.2f}°\n"

        # ================== LINE (OPTIONAL) ==================
        if lineA and lineA.GetNumberOfControlPoints() >= 2:
            p1 = np.array(lineA.GetNthControlPointPositionWorld(0))
            p2 = np.array(lineA.GetNthControlPointPositionWorld(1))
            v = p2 - p1

            if np.linalg.norm(v) > 0:
                v = v / np.linalg.norm(v)

                angleLA_PA = 90 - np.degrees(np.arccos(abs(np.dot(v, nA))))
                angleLA_PB = 90 - np.degrees(np.arccos(abs(np.dot(v, nB))))

                resultText += f"Góc Line A – Plane A: {angleLA_PA:.2f}°\n"
                resultText += f"Góc Line A – Plane B: {angleLA_PB:.2f}°\n"
        else:
            resultText += "(Không có Line)\n"

        # ================== POINT A ==================
        if pointA and pointA.GetNumberOfControlPoints() >= 1:
            pA = np.array(pointA.GetNthControlPointPositionWorld(0))

            dA_PA = abs(np.dot(pA - oA, nA))
            dA_PB = abs(np.dot(pA - oB, nB))

            resultText += f"Point A → Plane A: {dA_PA:.2f} mm\n"
            resultText += f"Point A → Plane B: {dA_PB:.2f} mm\n"

        # ================== POINT B ==================
        if pointB and pointB.GetNumberOfControlPoints() >= 1:
            pB = np.array(pointB.GetNthControlPointPositionWorld(0))

            dB_PA = abs(np.dot(pB - oA, nA))
            dB_PB = abs(np.dot(pB - oB, nB))

            resultText += f"Point B → Plane A: {dB_PA:.2f} mm\n"
            resultText += f"Point B → Plane B: {dB_PB:.2f} mm\n"

        # ================== POINT A – POINT B ==================
        if pointA and pointB and \
        pointA.GetNumberOfControlPoints() >= 1 and \
        pointB.GetNumberOfControlPoints() >= 1:

            dAB = np.linalg.norm(pA - pB)
            resultText += f"Point A – Point B: {dAB:.2f} mm\n"

        self.resultLabel.text = resultText



    def createFiducialSelector(self, tooltip):
        s = slicer.qMRMLNodeComboBox()
        s.nodeTypes = ["vtkMRMLMarkupsFiducialNode"]
        s.selectNodeUponCreation = True
        s.addEnabled = True
        s.noneEnabled = False
        s.setMRMLScene(slicer.mrmlScene)
        s.setToolTip(tooltip)
        return s

    def onModeChanged(self):
        is4Pt = self.radio4pt.isChecked()
        self._currentMode = 4 if is4Pt else 3
        # self.selectorIF.setEnabled(is4Pt)


    def onStep1(self):
        # if not self._checkInputs(1): return
        try:
            qt.QApplication.setOverrideCursor(qt.Qt.WaitCursor)
            self.logic.run_step_1_msp(mode=self._currentMode)
            qt.QMessageBox.information(None, "Xong", "Đã tạo MSP và Mirror.")
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi B1", str(e))
        finally:
            qt.QApplication.restoreOverrideCursor()

    def onStep2(self):
        return True

    # --- GENIOPLASTY HANDLERS (NEW B2) ---
    def onMirrorLCut(self):
        srcNode = self.lCutCurveSelector.currentNode()
        if not srcNode:
            qt.QMessageBox.warning(None, "Lỗi", "Hãy chọn đường L trước!")
            return
            
        try:
            # Tạo đường đối xứng
            mirrorNode = self.logic.create_mirror_curve_node(srcNode, "L_Mirror")
            
            # Cập nhật lại ComboBox để nó hiển thị L_Mirror ngay lập tức
            self.lCutCurveSelector.setCurrentNode(mirrorNode)
            
            qt.QMessageBox.information(None, "Thành công", "Đã tạo đường L_Mirror đối xứng!")
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi logic", str(e))

    def onInitGenio(self):
        try:
            lCutNode = self.lCutCurveSelector.currentNode()
            # Tìm đường đối xứng trong Scene dựa trên tên bạn đã đặt ở bước trước
            lMirrorNode = slicer.util.getNode("L_Mirror") 
            
            if not lCutNode:
                qt.QMessageBox.warning(None, "Thiếu input", "Hãy chọn đường cắt L trước!")
                return

            if lMirrorNode:
                # Nếu đã có đường đối xứng, tạo mặt phẳng qua cả hai
                self.logic.init_genio_plane_from_dual_curves(lCutNode, lMirrorNode)
                msg = "Đã tạo mặt phẳng cân đối dựa trên L và L_Mirror."
            else:
                # Nếu chưa có đối xứng, tạo mặt phẳng dựa trên 1 đường và điểm Me như cũ
                meNode = self.selectorMe.currentNode()
                self.logic.init_genio_plane_from_curve(lCutNode, meNode)
                msg = "Chưa có L_Mirror, mặt phẳng được tạo dựa trên đường L đơn lẻ."

            qt.QMessageBox.information(None, "Genioplasty", msg)
        
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi Genio", str(e))

    def onExecGenio(self):
        if not self.mandibleSelector.currentNode():
             qt.QMessageBox.warning(None, "Thiếu input", "Chưa chọn xương hàm!")
             return
        try:
            qt.QApplication.setOverrideCursor(qt.Qt.WaitCursor)
            
            nodeMe = self.selectorMe.currentNode()
            mandibleNode = self.mandibleSelector.currentNode()
            
            # Thực hiện cắt trên xương gốc
            self.logic.run_genioplasty_cut(
                boneNode=mandibleNode, # Truyền xương gốc
                plane_name="Genio_Cut_Plane",
                nodeMe=nodeMe 
            )
            
            qt.QMessageBox.information(None, "Genioplasty", "Đã cắt cằm thành công! \nHãy kéo Widget trong 3D View để trượt xương. \nĐiểm Me sẽ di chuyển theo.")
        except Exception as e:
             qt.QMessageBox.critical(None, "Lỗi Genio", str(e))
        finally:
            qt.QApplication.restoreOverrideCursor()

    # --- CALC GO HANDLERS (NEW B3) ---
    def onStep3(self):
        # if not self._checkInputs(3): return
        try:
            qt.QApplication.setOverrideCursor(qt.Qt.WaitCursor)
            target_angle = self.angleSlider.value
            
            # Lưu ý: Lúc này Me đã bị di chuyển bởi Genioplasty
            # Logic get_pos sẽ tự động lấy toạ độ thế giới mới của Me
            
            results = self.logic.run_step_3_calculate_go(
                target_angle_deg=target_angle
            )
            
            msg = f"Đã tính xong điểm Go mới (Góc {target_angle}°).\n"
            if "R" in results: msg += f"- Phải: {results['R']:.1f}°\n"
            if "L" in results: msg += f"- Trái: {results['L']:.1f}°\n"
            qt.QMessageBox.information(None, "Kết quả B3", msg)
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi B3", str(e))
        finally:
            qt.QApplication.restoreOverrideCursor()

    def onStep4(self):
        try:
            qt.QApplication.setOverrideCursor(qt.Qt.WaitCursor)
            
            if not self.logic.msp_origin is not None:
                qt.QMessageBox.warning(None, "Cảnh báo", "Chưa có MSP. Hãy chạy Bước 1 trước!")
                return
            
            if not self.curveSelector.currentNode():
                qt.QMessageBox.warning(None, "Cảnh báo", "Chưa chọn đường cong (Curve) để cắt!")
                return

            yaw_val = self.yawSlider.value
            curveNode = self.curveSelector.currentNode()
            mandibleNode = self.mandibleSelector.currentNode() or slicer.util.getNode('Mandible')
            

            # Logic sẽ tự động tìm 'Mandible_Body' (kết quả của genio) để cắt tiếp
            self.logic.run_step_4_create_sheets_and_cut(
                mandibleNode,
                yaw_degrees=yaw_val,
                curveNode=curveNode
            )
            qt.QMessageBox.information(None, "Xong", f"Đã tạo Ribbon (Yaw={yaw_val}°) và cắt xương thành công.")
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi B4", str(e))
        finally:
            qt.QApplication.restoreOverrideCursor()

    def onStep5(self):
        """Bước 5: Tạo máng hướng dẫn hiển thị trên màn hình 3D."""
        try:
            qt.QApplication.setOverrideCursor(qt.Qt.WaitCursor)
            
        
            current_clearance = self.clearanceSpinBox.value
            current_shell = self.shellSpinBox.value
            
            # Gọi logic tạo máng (View only)
            self.logic.run_step_5_create_fragment_guides(current_clearance, current_shell)
            
            qt.QMessageBox.information(None, "Thành công", "Đã tạo máng hướng dẫn (Guide). Hãy kiểm tra trên màn hình 3D trước khi xuất file.")
            
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi B5", f"Không thể tạo máng: {str(e)}")
        finally:
            qt.QApplication.restoreOverrideCursor()

    def onOCMirror(self):
        try:
            qt.QApplication.setOverrideCursor(qt.Qt.WaitCursor)
            
            if not self.logic.msp_origin is not None:
                qt.QMessageBox.warning(None, "Cảnh báo", "Chưa có MSP. Hãy chạy Bước 1 trước!")
                return
            
            if not self.curveSelector.currentNode():
                qt.QMessageBox.warning(None, "Cảnh báo", "Chưa chọn đường cong (Curve) để cắt!")
                return
            # Logic để tạo OC Mirror
            self.logic.run_step_4_create_oc_mirror(self.curveSelector.currentNode())
            
            qt.QMessageBox.information(None, "Thành công", "Đã tạo OC Mirror thành công.")
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi", f"Không thể tạo OC Mirror: {str(e)}")
        finally:
            qt.QApplication.restoreOverrideCursor()

    def onStep6(self):
        outputFolder = qt.QFileDialog.getExistingDirectory(None, "Chọn thư mục lưu STL")
        if not outputFolder: return
        try:
            self.logic.run_step_5_export(outputFolder)
            qt.QMessageBox.information(None, "Xong", f"Đã xuất file vào:\n{outputFolder}")
        except Exception as e:
            qt.QMessageBox.critical(None, "Lỗi Xuất file", str(e))

    def plane_from_three_points(self, p1, p2, p3):
        n = np.cross(p2-p1, p3-p1); n /= np.linalg.norm(n)
        return (p1+p2+p3)/3.0, n

    def onCreatePlaneFromPoints(self):
        p1 = self.planePoint1Selector.currentNode()
        p2 = self.planePoint2Selector.currentNode()
        p3 = self.planePoint3Selector.currentNode()
        p4 = self.planePoint4Selector.currentNode()

        if not (p1 and p2 and p3):
            slicer.util.messageBox("Please select at least 3 points")
            return
        points = []

        for node in [p1, p2, p3]:
            pos = [0, 0, 0]
            node.GetNthControlPointPosition(0, pos)
            points.append(pos)

        if p4:
            pos4 = [0, 0, 0]
            p4.GetNthControlPointPosition(0, pos4)
            points.append(pos4)

        # Tạo plane
        if len(points) == 3:
            origin, normal = self.plane_from_three_points(points[0], points[1], points[2])
        else:
            origin, normal = self.fit_plane_svd(points)

        planeNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode")
        planeNode.SetName("CustomPlane")
        planeNode.SetOrigin(origin)
        planeNode.SetNormal(normal)

        slicer.util.messageBox("Custom plane created successfully!")



# ==============================================================================
#  CLASS 3: LOGIC (UPDATED FOR WORKFLOW)
# ==============================================================================
class gotxuonghamLogic(ScriptedLoadableModuleLogic):
    def __init__(self):
        ScriptedLoadableModuleLogic.__init__(self)
        self.msp_origin = None
        self.msp_normal = None
        self.msp_name = "MSP_Auto"

    def get_pos(self, node):
        if not node or node.GetNumberOfControlPoints() == 0: return None
        pos = [0, 0, 0]
        # Hàm này lấy World Position, tức là nếu Node bị Transform, nó sẽ lấy toạ độ sau khi dịch chuyển
        node.GetNthControlPointPositionWorld(0, pos)
        return np.array(pos)

    # --------------------------------------------------------------------------
    # BƯỚC 1: MSP & MIRROR
    # --------------------------------------------------------------------------
    def run_step_1_msp(self,mode=3):

        pNa_node = slicer.util.getNode('N')
        pBa_node = slicer.util.getNode('Ba')
        pOp_node = slicer.util.getNode('Op')
        pIF_node = slicer.util.getNode('IF')

        pNa = self.get_pos(pNa_node)
        pBa = self.get_pos(pBa_node)
        pOp = self.get_pos(pOp_node)
        pIF = self.get_pos(pIF_node)



        mandibleNode= slicer.util.getNode('Mandible')


        if mode == 3:
            origin, normal = self.plane_from_three_points(pNa, pBa, pOp)
        elif mode == 4:
            origin, normal = self.fit_plane_svd([pNa, pBa, pOp, pIF])
        

        # Định hướng normal: X > 0 (Right)
        if np.dot(normal, [1,0,0]) < 0: normal = -normal
        
        self.msp_origin = origin
        self.msp_normal = normal

        self.create_markups_plane(self.msp_name, origin, normal, size=(250,250))
        self.mirror_model(mandibleNode, origin, normal, suffix="_Mirror")

    # --------------------------------------------------------------------------
    # BƯỚC 2 (MỚI): GENIOPLASTY
    # --------------------------------------------------------------------------

    def onCreatePlaneFromPoints(self):
        p1 = self.planePoint1Selector.currentNode()
        p2 = self.planePoint2Selector.currentNode()
        p3 = self.planePoint3Selector.currentNode()
        p4 = self.planePoint4Selector.currentNode()

        if not (p1 and p2 and p3):
            slicer.util.messageBox("Please select at least 3 points")
            return

        points = [p1, p2, p3]

        # Nếu có chọn thêm điểm thứ 4 thì dùng luôn
        if p4:
            points.append(p4)

        coords = []
        for p in points:
            pos = [0, 0, 0]
            p.GetNthControlPointPosition(0, pos)
            coords.append(pos)

        if len(coords) == 3:
            origin, normal = self.plane_from_three_points(*coords)
        else:
            origin, normal = self.fit_plane_svd(coords)

        planeNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsPlaneNode")
        planeNode.SetOrigin(origin)
        planeNode.SetNormal(normal)

        slicer.util.messageBox("Custom plane created successfully!")

    def init_genio_plane(self, meNode=None):
        planeName = "Genio_Cut_Plane"
        center = [0, 0, 0]
        if meNode:
            meNode.GetNthControlPointPositionWorld(0, center)
            center[2] += 12.0 # Lên trên
            center[1] += 5.0  # Ra sau
        else:
            center = [0, -60, -50]

        normal = [0.0, -0.3, 1.0] 
        norm_len = np.linalg.norm(normal)
        normal = [n/norm_len for n in normal]

        self.create_markups_plane(planeName, center, normal, size=(60, 50))
        print(f"✅ Đã tạo mặt phẳng '{planeName}'.")
        slicer.util.selectModule("Markups")

    def run_genioplasty_cut(self, boneNode, plane_name="Genio_Cut_Plane", nodeMe=None):
        # 1. Check Input
        try:
            planeNode = slicer.util.getNode(plane_name)
        except:
            raise ValueError("Chưa có mặt phẳng cắt (Genio_Cut_Plane)!")

        print(f"🔪 Đang cắt '{boneNode.GetName()}'...")

        # 2. Ẩn xương cũ
        boneNode.GetDisplayNode().SetVisibility(False)

        # 3. Lấy thông số mặt phẳng
        planeNormal = [0.0]*3; planeOrigin = [0.0]*3
        planeNode.GetNormalWorld(planeNormal)
        planeNode.GetOriginWorld(planeOrigin)

        planeUpper = vtk.vtkPlane()
        planeUpper.SetNormal(planeNormal); planeUpper.SetOrigin(planeOrigin)
        planeLower = vtk.vtkPlane()
        planeLower.SetNormal([-n for n in planeNormal]); planeLower.SetOrigin(planeOrigin)

        planesBody = vtk.vtkPlaneCollection(); planesBody.AddItem(planeUpper)
        planesChin = vtk.vtkPlaneCollection(); planesChin.AddItem(planeLower)

        # 4. Clean & Cut
        triFilter = vtk.vtkTriangleFilter()
        triFilter.SetInputData(boneNode.GetPolyData())
        triFilter.Update()
        
        normFilter = vtk.vtkPolyDataNormals()
        normFilter.SetInputData(triFilter.GetOutput())
        normFilter.AutoOrientNormalsOn(); normFilter.ConsistencyOn()
        normFilter.Update()
        cleanInput = normFilter.GetOutput()

        def perform_cut(poly, planes):
            clipper = vtk.vtkClipClosedSurface()
            clipper.SetInputData(poly)
            clipper.SetClippingPlanes(planes)
            clipper.SetGenerateFaces(True) 
            clipper.SetScalarModeToLabels()
            clipper.Update()
            
            # Keep largest region
            conn = vtk.vtkConnectivityFilter()
            conn.SetInputData(clipper.GetOutput())
            conn.SetExtractionModeToLargestRegion()
            conn.Update()
            return conn.GetOutput()

        chinPoly = perform_cut(cleanInput, planesChin)

        if chinPoly.GetNumberOfPoints() == 0:
            raise ValueError("Không cắt được mảnh cằm nào! Hãy chỉnh lại mặt phẳng.")

        # 5. Hiển thị kết quả
        # Quan trọng: Body đặt tên là Mandible_Body để bước sau nhận diện
        chinNode = self.create_model_node("Chin_Fragment", chinPoly, color=(1.0, 0.6, 0.6))
        
        planeNode.GetDisplayNode().SetVisibility(False)

        # 6. Tạo Slider Transform
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode("Genio_Slider"))
        except: pass

        transformNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode")
        transformNode.SetName("Genio_Slider")
        transformNode.CreateDefaultDisplayNodes()
        
        # Gắn Cằm và điểm Me vào Transform
        chinNode.SetAndObserveTransformNodeID(transformNode.GetID())
        if nodeMe:
            nodeMe.SetAndObserveTransformNodeID(transformNode.GetID())

        # Setup Widget
        dn = transformNode.GetDisplayNode()
        if dn: dn.SetEditorVisibility(True)
        
        mat = vtk.vtkMatrix4x4()
        mat.SetElement(0, 3, planeOrigin[0])
        mat.SetElement(1, 3, planeOrigin[1])
        mat.SetElement(2, 3, planeOrigin[2])
        # transformNode.SetMatrixTransformToParent(mat) 

        print("✅ Genioplasty hoàn tất.")
        slicer.util.selectModule("Transforms")

    # --------------------------------------------------------------------------
    # BƯỚC 3: TÍNH GO (SAU KHI ME ĐÃ DI CHUYỂN)
    # --------------------------------------------------------------------------

    def pick_gonion_outer(self, Me, Co, mand_pd, O_msp, N_msp, side_label, target_angle_deg, ratio=2.0):
        # Code cũ giữ nguyên logic toán học
        Y = np.linalg.norm(Co - Me)
        alpha_rad = math.radians(target_angle_deg)
        denom = 1.0 + ratio**2 - 2.0 * ratio * math.cos(alpha_rad)
        if denom <= 1e-12: raise ValueError("Góc không hợp lệ")
        d = Y / math.sqrt(denom)
        L = ratio * d 
        u = (Me - Co) / Y 
        a = (d**2 - L**2 + Y**2) / (2.0 * Y)
        P0 = Co + a * u

        plane = vtk.vtkPlane()
        plane.SetOrigin(P0); plane.SetNormal(u)
        cutter = vtk.vtkCutter()
        cutter.SetInputData(mand_pd); cutter.SetCutFunction(plane); cutter.Update()
        
        cutPoly = cutter.GetOutput()
        if cutPoly.GetNumberOfPoints() == 0: raise ValueError(f"[{side_label}] Vết cắt rỗng.")

        points = vtk.util.numpy_support.vtk_to_numpy(cutPoly.GetPoints().GetData())
        vec_P_Co = Co - points; vec_P_Me = Me - points
        norm_P_Co = np.linalg.norm(vec_P_Co, axis=1)
        norm_P_Me = np.linalg.norm(vec_P_Me, axis=1)

        mask = (norm_P_Co > 1e-6) & (norm_P_Me > 1e-6)
        points = points[mask]; vec_P_Co = vec_P_Co[mask]; vec_P_Me = vec_P_Me[mask]
        norm_P_Co = norm_P_Co[mask]; norm_P_Me = norm_P_Me[mask]

        dot = np.sum(vec_P_Co * vec_P_Me, axis=1)
        angles = np.degrees(np.arccos(np.clip(dot / (norm_P_Co * norm_P_Me), -1, 1)))

        angle_diff = np.abs(angles - target_angle_deg)
        lat_dist = np.dot(points - O_msp, N_msp)
        side_sign = np.sign(np.dot(Co - O_msp, N_msp))
        penalty = np.where(np.sign(lat_dist) != side_sign, 1000.0, 0.0)
        z_score = (points[:, 2] - np.min(points[:, 2])) / (np.ptp(points[:, 2]) + 1e-6) * 5.0
        
        best_idx = np.argmin(angle_diff + penalty + z_score)
        return points[best_idx]

    

    # --------------------------------------------------------------------------
    # BƯỚC 5: GUIDE & UTILS (GIỮ NGUYÊN)
    # --------------------------------------------------------------------------
    def run_step_4_create_guides_robust(self, mandibleNode=None):
        # Ưu tiên tạo guide trên mandible_final (kết quả cuối cùng của Body)
        target = slicer.util.getNode("mandible_final")
        if not target: target = slicer.util.getNode("Mandible_Body")
        if not target: target = mandibleNode
        
        if not target: raise ValueError("Không tìm thấy xương để tạo guide")
        
        CLEARANCE = 0.2; SHELL = 2.0; H = 18.0
        if slicer.util.getNodes("cut_1") and slicer.util.getNodes("CoR"):
            self.create_band_guide_on_bone(target, "cut_1", "guide_bone_1", "CoR", CLEARANCE, SHELL, H)
        if slicer.util.getNodes("cut_2") and slicer.util.getNodes("CoL"):
            self.create_band_guide_on_bone(target, "cut_2", "guide_bone_2", "CoL", CLEARANCE, SHELL, H)


    def create_band_guide_on_bone(self, boneNode, cutName, guideName, upLandmarkName, 
                                  clearance=0.2, thickness=2.0, height=15.0):
        bonePD = self.ensure_normals(boneNode.GetPolyData())
        cutNode = slicer.util.getNode(cutName)
        cutPD = self.ensure_normals(cutNode.GetPolyData())
        pUp = self.get_pos(slicer.util.getNode(upLandmarkName))
        
        bounds = [0]*6; cutPD.GetBounds(bounds)
        margin = height + 10.0
        bounds = [bounds[0]-margin, bounds[1]+margin, bounds[2]-margin, bounds[3]+margin, bounds[4]-margin, bounds[5]+margin]
        
        impBone = vtk.vtkImplicitPolyDataDistance(); impBone.SetInput(bonePD)
        res = 0.4; dim = [int((bounds[1]-bounds[0])/res), int((bounds[3]-bounds[2])/res), int((bounds[5]-bounds[4])/res)]
        
        sample = vtk.vtkSampleFunction(); sample.SetImplicitFunction(impBone); sample.SetModelBounds(bounds); sample.SetSampleDimensions(dim); sample.ComputeNormalsOff()
        thresh = vtk.vtkImageThreshold(); thresh.SetInputConnection(sample.GetOutputPort())
        thresh.ThresholdBetween(clearance, clearance + thickness); thresh.SetInValue(1); thresh.SetOutValue(0); thresh.SetOutputScalarTypeToUnsignedChar()
        
        mc = vtk.vtkDiscreteMarchingCubes(); mc.SetInputConnection(thresh.GetOutputPort()); mc.SetValue(0, 1); mc.Update()
        smoother = vtk.vtkWindowedSincPolyDataFilter(); smoother.SetInputConnection(mc.GetOutputPort()); smoother.SetNumberOfIterations(10); smoother.NormalizeCoordinatesOn(); smoother.Update()
        shellPD = smoother.GetOutput()
        if shellPD.GetNumberOfPoints() == 0: return

        impCut = vtk.vtkImplicitPolyDataDistance(); impCut.SetInput(cutPD)
        dist_up = impCut.EvaluateFunction(pUp)
        sign_up = 1.0 if dist_up >= 0 else -1.0
        
        clipper1 = vtk.vtkClipPolyData(); clipper1.SetInputData(shellPD); clipper1.SetClipFunction(impCut); clipper1.SetValue(0.0)
        if sign_up > 0: clipper1.InsideOutOn()
        else: clipper1.InsideOutOff()
        clipper1.Update()
        
        clipper2 = vtk.vtkClipPolyData(); clipper2.SetInputData(clipper1.GetOutput()); clipper2.SetClipFunction(impCut)
        cut_value = height if sign_up > 0 else -height
        clipper2.SetValue(cut_value)
        if sign_up > 0: clipper2.InsideOutOff()
        else: clipper2.InsideOutOn()
        clipper2.Update()
        bandShell = clipper2.GetOutput()
        
        if self.msp_origin is not None:
            planeMSP = vtk.vtkPlane(); planeMSP.SetOrigin(self.msp_origin); planeMSP.SetNormal(self.msp_normal)
            vec_lat = pUp - self.msp_origin
            keep_pos = (np.dot(vec_lat, self.msp_normal) >= 0)
            clipper3 = vtk.vtkClipPolyData(); clipper3.SetInputData(bandShell); clipper3.SetClipFunction(planeMSP)
            if keep_pos: clipper3.InsideOutOn()
            else: clipper3.InsideOutOff()
            clipper3.Update()
            finalShell = clipper3.GetOutput()
        else: finalShell = bandShell

        clean = vtk.vtkCleanPolyData(); clean.SetInputData(finalShell); clean.Update()
        conn = vtk.vtkPolyDataConnectivityFilter(); conn.SetInputConnection(clean.GetOutputPort()); conn.SetExtractionModeToLargestRegion(); conn.Update()
        self.create_model_node(guideName, conn.GetOutput(), color=(0.6, 1.0, 0.6), opacity=1.0)

    # --------------------------------------------------------------------------
    # BƯỚC 6: XUẤT TẤT CẢ DỮ LIỆU SANG STL (CẬP NHẬT)
    # --------------------------------------------------------------------------
    def run_step_5_export(self, folder):
        """
        Xuất các mảnh xương và máng hướng dẫn ra thư mục chỉ định.
        """
        # Danh sách các node quan trọng cần xuất
        nodes = [
            "bone_1",                   # Mảnh xương gọt phải
            "bone_2",                   # Mảnh xương gọt trái
            "temp_mand_after_right_left", # Gom 2 mảnh bone_1 và bone_2
            "temp_mand_after_right",    # Xương hàm sau khi cắt phải
            "temp_mand_after_left",     # Xương hàm sau khi cắt trái
            "Mang_R_1",                 # Máng phải 1
            "Mang_R_2",                 # Máng phải 2
            "Mang_L_1",                 # Máng trái 1
            "Mang_L_2",                 # Máng trái 2
            "Final_Guide_bone_1",       # Máng hướng dẫn phải
            "Final_Guide_bone_2"        # Máng hướng dẫn trái
        ]
        
        count = 0
        if not os.path.exists(folder):
            os.makedirs(folder)

        print(f"--- Đang bắt đầu xuất STL vào: {folder} ---")
        
        for name in nodes:
            try:
                node = slicer.util.getNode(name)
                if node:
                    file_path = os.path.join(folder, f"{name}.stl")
                    # Lưu node dưới dạng STL
                    success = slicer.util.saveNode(node, file_path)
                    if success:
                        print(f"✅ Đã xuất: {file_path}")
                        count += 1
            except Exception as e:
                # Bỏ qua nếu không tìm thấy node (người dùng chưa chạy bước đó)
                pass
        
        print(f"--- Hoàn tất! Đã xuất thành công {count} tệp tin. ---")
        return count

    # --- HELPER UTILS (COPY FROM ORIGINAL) ---
    def mirror_points_array(self, points, plane_org, plane_norm):
        mirrored = []; n = np.array(plane_norm); o = np.array(plane_org)
        for p in points:
            p_arr = np.array(p)
            mirrored.append(p_arr - 2 * np.dot(p_arr - o, n) * n)
        return np.array(mirrored)

    def plane_from_three_points(self, p1, p2, p3):
        n = np.cross(p2-p1, p3-p1); n /= np.linalg.norm(n)
        return (p1+p2+p3)/3.0, n

    def fit_plane_svd(self, points):
        pts = np.array(points); c = np.mean(pts, axis=0)
        _, _, vh = np.linalg.svd(pts - c)
        return c, vh[2, :]

    def create_markups_plane(self, name, o, n, size):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        p = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLMarkupsPlaneNode', name)
        p.SetOriginWorld(o); p.SetNormalWorld(n); p.SetSize(*size)

    def mirror_model(self, src, o, n, suffix):
        if not src: return None
        nn = np.array(n).reshape(3,1); oo = np.array(o).reshape(3,1)
        R = np.eye(3) - 2 * np.dot(nn, nn.T); t = 2 * np.dot(nn.T, oo) * nn
        m = vtk.vtkMatrix4x4()
        for r in range(3):
            for c in range(3): m.SetElement(r, c, float(R[r, c]))
            m.SetElement(r, 3, float(t[r, 0]))
        cloned = slicer.mrmlScene.CopyNode(src); cloned.SetName(src.GetName() + suffix)
        trans = vtk.vtkTransform(); trans.SetMatrix(m)
        pdf = vtk.vtkTransformPolyDataFilter(); pdf.SetInputData(cloned.GetPolyData()); pdf.SetTransform(trans); pdf.Update()
        cloned.SetAndObservePolyData(pdf.GetOutput())
        if cloned.GetDisplayNode(): cloned.GetDisplayNode().SetOpacity(0.5); cloned.GetDisplayNode().SetColor(1, 1, 0)
        return cloned

    def ensure_normals(self, pd):
        n=vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.ConsistencyOn(); n.SplittingOff(); n.AutoOrientNormalsOn(); n.Update()
        return n.GetOutput()

    def create_model_node(self, name, pd, color=(1,1,1), opacity=1.0, visibility=True):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        n = slicer.modules.models.logic().AddModel(pd); n.SetName(name)
        dn = n.GetDisplayNode()
        dn.SetColor(color); dn.SetOpacity(opacity); dn.SetVisibility(visibility); dn.SetBackfaceCulling(0)
        return n

    def split_bone_by_sheet(self, bone, sheet, msp_o, msp_n):
        imp = vtk.vtkImplicitPolyDataDistance()
        imp.SetInput(sheet)
        
        c = vtk.vtkClipPolyData()
        c.SetInputData(bone)
        c.SetClipFunction(imp)
        c.SetValue(0)
        
        # Lấy 2 phần sau khi cắt
        c.InsideOutOff(); c.Update()
        p1 = self.keep_largest_island(c.GetOutput())
        
        c.InsideOutOn(); c.Update()
        p2 = self.keep_largest_island(c.GetOutput())
        
        # Tính tâm để so sánh khoảng cách tới trục giữa (MSP)
        c1 = np.array(self.get_center(p1))
        c2 = np.array(self.get_center(p2))
        
        # Khoảng cách từ tâm đến mặt phẳng MSP
        dist1 = abs(np.dot(c1 - msp_o, msp_n))
        dist2 = abs(np.dot(c2 - msp_o, msp_n))
        
        # PRINT DEBUG: Để bạn kiểm tra con số thực tế trong Console
        print(f"--- So sánh khoảng cách MSP: d1={dist1:.2f}, d2={dist2:.2f} ---")
        
        # Phần nào nằm XA mặt phẳng giữa hơn thì đó là miếng xương rời (Góc hàm)
        if dist1 > dist2:
            return p1, p2
        else:
            return p2, p1 # ĐẢO NGƯỢC LẠI NẾU p2 XA HƠN

    def keep_largest_island(self, pd):
        c=vtk.vtkPolyDataConnectivityFilter(); c.SetInputData(pd); c.SetExtractionModeToLargestRegion(); c.Update()
        cl=vtk.vtkCleanPolyData(); cl.SetInputConnection(c.GetOutputPort()); cl.Update()
        return cl.GetOutput()

    def get_center(self, pd):
        c=vtk.vtkCenterOfMass(); c.SetInputData(pd); c.Update()
        return c.GetCenter()

    def create_fiducial_node(self, name, pos, color=(1,0,0)):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        n = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode", name)
        n.AddControlPointWorld(vtk.vtkVector3d(pos[0], pos[1], pos[2]))
        n.GetDisplayNode().SetSelectedColor(color)
        
    def create_angle_node(self, name, p1, p2, p3):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        n = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsAngleNode", name)
        n.AddControlPointWorld(vtk.vtkVector3d(p1)); n.AddControlPointWorld(vtk.vtkVector3d(p2)); n.AddControlPointWorld(vtk.vtkVector3d(p3))
        n.GetDisplayNode().SetColor(1, 1, 0)

    def calculate_angle_deg(self, A, B, C):
        BA = A - B; BC = C - B
        norm1 = np.linalg.norm(BA)
        norm2 = np.linalg.norm(BC)
        if norm1 == 0 or norm2 == 0: return 0.0
        cosine_angle = np.dot(BA, BC) / (norm1 * norm2)
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        return np.degrees(angle)

    def solidify(self, polyData, thickness=1.0):
        extruder = vtk.vtkLinearExtrusionFilter()
        extruder.SetInputData(polyData)
        extruder.SetExtrusionTypeToNormalExtrusion()
        extruder.SetScaleFactor(thickness)
        extruder.Update()
        cleaner = vtk.vtkCleanPolyData()
        cleaner.SetInputData(extruder.GetOutput())
        cleaner.Update()
        return cleaner.GetOutput()
    
    def smooth_model(self, polyData, iterations=30, relaxation=0.2):
        smoothFilter = vtk.vtkSmoothPolyDataFilter()
        smoothFilter.SetInputData(polyData)
        smoothFilter.SetNumberOfIterations(iterations)
        smoothFilter.SetRelaxationFactor(relaxation)
        smoothFilter.FeatureEdgeSmoothingOff()
        smoothFilter.BoundarySmoothingOn()
        smoothFilter.Update()
        cleaner = vtk.vtkCleanPolyData()
        cleaner.SetInputData(smoothFilter.GetOutput())
        cleaner.Update()
        return cleaner.GetOutput()

    def rotate_vector(self, vector, axis, angle_degrees):
        theta = math.radians(angle_degrees)
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        cross_prod = np.cross(axis, vector)
        return vector * cos_t + cross_prod * sin_t

    def create_ribbon_polydata(self, curve_node, angle, depth, out, ext_f, ext_b, num_samples=100):
        if not curve_node: return None
        
        # 1. Lấy Tọa độ điểm điều khiển gốc
        control_pts = []
        n_control = curve_node.GetNumberOfControlPoints()
        if n_control < 2: return None
        for i in range(n_control):
            p = [0.0]*3
            curve_node.GetNthControlPointPosition(i, p)
            control_pts.append(np.array(p))
        control_pts = np.array(control_pts)

        # 2. LẤY MẪU LẠI ĐƯỜNG CONG (Resampling)
        # *Sử dụng Cardinal Spline (hoặc logic tương đương) để tạo nhiều điểm mượt hơn.*
        # GIẢ ĐỊNH self.resample_cardinal (từ Bishop Frame script) có sẵn
        if hasattr(self, 'resample_cardinal'):
            pts = self.resample_cardinal(control_pts, num_samples)
        else:
            # Fallback đơn giản: chỉ dùng control points nếu resampling không có
            pts = control_pts
            
        # 3. Kéo dài đầu/đuôi (Extension)
        # GIẢ ĐỊNH self.extend_polyline có sẵn
        if hasattr(self, 'extend_polyline'):
            ext_len = ext_f + ext_b # Chỉ dùng một tham số tổng hợp cho đơn giản
            pts = self.extend_polyline(pts, ext_len/2.0)
        else:
            # Logic kéo dài thủ công gốc (đã được làm mượt hơn do resampling)
            if ext_b > 0:
                v = pts[0] - pts[1]
                nm = np.linalg.norm(v)
                if nm > 0: pts = np.insert(pts, 0, pts[0] + (v/nm)*ext_b, axis=0)
            if ext_f > 0:
                v = pts[-1] - pts[-2]
                nm = np.linalg.norm(v)
                if nm > 0: pts = np.append(pts, [pts[-1] + (v/nm)*ext_f], axis=0)

        # 4. Tính toán Tiếp tuyến (Tangent)
        # GIẢ ĐỊNH self.tangents (từ Bishop Frame script) có sẵn
        if hasattr(self, 'tangents'):
            Tangents = self.tangents(pts)
        else:
            # Fallback: Tính tangents thô
            Tangents = np.zeros_like(pts)
            for i in range(len(pts)):
                if i == 0: v = pts[1] - pts[0]
                elif i == len(pts)-1: v = pts[-1] - pts[-2]
                else: v = pts[i+1] - pts[i-1]
                nm = np.linalg.norm(v)
                Tangents[i] = v / nm if nm > 0 else v


        # 5. Xây dựng PolyData từ các điểm (Ribbon Construction)
        points_vtk = vtk.vtkPoints()
        cells_vtk = vtk.vtkCellArray()

        for i in range(len(pts)):
            curr_p = pts[i]
            tangent = Tangents[i]
            
            # Logic chọn Up vector (giữ nguyên để tránh lỗi singularity)
            if abs(tangent[2]) < 0.9:
                up = np.array([0.0, 0.0, 1.0])
            else:
                up = np.array([0.0, 1.0, 0.0])

            # Base normal (vuông góc với tangent)
            base_cut = np.cross(up, tangent)
            nm_bc = np.linalg.norm(base_cut)
            if nm_bc == 0: continue
            base_cut /= nm_bc

            # Quay base_cut (yaw) quanh tangent
            final_dir = self.rotate_vector(base_cut, tangent, angle)

            # Đảm bảo hướng cắt luôn hướng về trung tâm (Lặp lại logic gốc)
            vec_to_origin = -curr_p
            if np.dot(final_dir, vec_to_origin) < 0: 
                final_dir = -final_dir # Đảo hướng nếu cần

            # Tọa độ điểm IN và OUT
            p_in = curr_p + final_dir * depth
            p_out = curr_p - final_dir * out
            
            # Thêm điểm
            idx_in = points_vtk.InsertNextPoint(p_in)
            idx_out = points_vtk.InsertNextPoint(p_out)
            
            # Nối tam giác (Tessellation)
            if i > 0:
                # Lấy index của điểm trước đó
                idx_in_prev = idx_in - 2
                idx_out_prev = idx_out - 2
                
                # Tam giác 1
                tri1 = vtk.vtkTriangle()
                tri1.GetPointIds().SetId(0, idx_in_prev)
                tri1.GetPointIds().SetId(1, idx_out_prev)
                tri1.GetPointIds().SetId(2, idx_out)
                cells_vtk.InsertNextCell(tri1)
                
                # Tam giác 2
                tri2 = vtk.vtkTriangle()
                tri2.GetPointIds().SetId(0, idx_in_prev)
                tri2.GetPointIds().SetId(1, idx_out)
                tri2.GetPointIds().SetId(2, idx_in)
                cells_vtk.InsertNextCell(tri2)

        # 6. Hoàn thiện PolyData và tính toán Normals
        poly = vtk.vtkPolyData()
        poly.SetPoints(points_vtk)
        poly.SetPolys(cells_vtk)
        
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(60.0)
        normals.Update()
        
        return normals.GetOutput()
    
    
    def unit(self, v):
        v = np.asarray(v, float)
        n = np.linalg.norm(v)
        return v/n if n > 1e-8 else v

    def tangents(self, P):
        T = np.zeros_like(P)
        for i in range(len(P)):
            if i == 0: v = P[1] - P[0]
            elif i == len(P)-1: v = P[-1] - P[-2]
            else: v = P[i+1] - P[i-1]
            T[i] = self.unit(v)
        return T

    def resample_cardinal(self, P, M):
        """Lấy mẫu lại đường cong bằng Cardinal Spline."""
        xs, ys, zs = vtk.vtkCardinalSpline(), vtk.vtkCardinalSpline(), vtk.vtkCardinalSpline()
        for i,(x,y,z) in enumerate(P):
            xs.AddPoint(i,x); ys.AddPoint(i,y); zs.AddPoint(i,z)
        N = len(P)
        out = np.zeros((M,3), float)
        for j in range(M):
            t = j*(N-1)/float(max(M-1,1))
            out[j] = [xs.Evaluate(t), ys.Evaluate(t), zs.Evaluate(t)]
        return out

    def extend_polyline(self, P, ext):
        """Mở rộng đường đa tuyến (polyline) ở hai đầu."""
        if ext <= 0: return P
        T = self.tangents(P)
        return np.vstack([
            P[0]  - T[0]*ext,
            P,
            P[-1] + T[-1]*ext
        ])
    
    def bishop_frame(self, P, O, N):
        """Tính toán hệ trục Bishop (T, U, V) dọc theo đường cong P, đảm bảo U hướng lateral."""
        T = self.tangents(P)
        U = np.zeros_like(T)
        V = np.zeros_like(T)
        up = np.array([0,0,1.0])

        for i in range(len(P)):
            w = P[i] - O             # từ MSP tới điểm trên OC
            side = np.sign(np.dot(w, N)) or 1.0 
            L = side * N             # Lateral sơ bộ (hướng ra khỏi MSP)

            u = L - T[i]*np.dot(L, T[i])
            if np.linalg.norm(u) < 1e-6:
                u = np.cross(up, T[i]) 
            u = self.unit(u)

            if np.dot(u, w) < 0:
                u = -u

            U[i] = u
            V[i] = self.unit(np.cross(T[i], U[i]))
        return U, V, T

    def build_sheet_polydata(self, P, Uo, lat_mm, med_mm):
        """Tạo vtkPolyData của tường cong (sheet) dựa trên P và hướng Uo."""
        N = len(P)
        pts  = vtk.vtkPoints()
        polys= vtk.vtkCellArray()

        for p in (P + Uo*lat_mm):
            pts.InsertNextPoint(*map(float,p))
        for p in (P - Uo*med_mm):
            pts.InsertNextPoint(*map(float,p))

        def tri(a,b,c):
            t = vtk.vtkTriangle()
            t.GetPointIds().SetId(0,a); t.GetPointIds().SetId(1,b); t.GetPointIds().SetId(2,c)
            polys.InsertNextCell(t)

        for i in range(N-1):
            a0,a1 = i, i+1         
            b0,b1 = i+N, i+1+N     
            tri(a0,b0,b1); tri(a0,b1,a1)

        pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(polys)
        return self.ensure_normals(pd)

    def mirror_polydata_about_plane(self, pd, O, N):
        """Phản chiếu PolyData qua mặt phẳng (O, N)."""
        n = N.reshape(3,1); R = np.eye(3) - 2.0*(n @ n.T)
        t = O - R @ O; M = np.eye(4); M[:3,:3] = R; M[:3,3]  = t
        mat = vtk.vtkMatrix4x4()
        for r in range(4):
            for c in range(4): mat.SetElement(r,c,float(M[r,c]))
        tf  = vtk.vtkTransform(); tf.SetMatrix(mat)
        flt = vtk.vtkTransformPolyDataFilter(); flt.SetTransform(tf)
        flt.SetInputData(pd); flt.Update()
        out = vtk.vtkPolyData(); out.DeepCopy(flt.GetOutput())
        return self.ensure_normals(out)

    def clip_by_plane(self, pd, O, N, keep_sign):
        """Cắt PolyData bởi mặt phẳng (O, N). keep_sign > 0: giữ phía cùng phía với N."""
        plane = vtk.vtkPlane(); plane.SetOrigin(*map(float,O)); plane.SetNormal(*map(float,N))
        clip = vtk.vtkClipPolyData(); clip.SetInputData(pd); clip.SetClipFunction(plane); clip.SetValue(0.0)
        if keep_sign > 0: clip.InsideOutOff()
        else: clip.InsideOutOn()
        clip.Update()
        return self.ensure_normals(clip.GetOutput())
    
    def create_mirror_curve_node(self, src_node, name):
        if not src_node or self.msp_origin is None or self.msp_normal is None: return None
        dest_node = slicer.mrmlScene.GetFirstNodeByName(name)
        if not dest_node:
            dest_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode", name)
        else:
            dest_node.RemoveAllControlPoints()

        plane_normal = np.array(self.msp_normal, dtype=float)
        plane_normal = plane_normal / np.linalg.norm(plane_normal)
        plane_origin = np.array(self.msp_origin, dtype=float)
        n = src_node.GetNumberOfDefinedControlPoints()

        for i in range(n):
            p_old = [0,0,0]
            src_node.GetNthControlPointPosition(i, p_old)
            p_old = np.array(p_old, dtype=float)
            v = p_old - plane_origin
            dist = np.dot(v, plane_normal)
            p_new = p_old - 2.0 * dist * plane_normal
            dest_node.AddControlPoint(p_new.tolist())
        return dest_node

    def get_pos(self, node):
        if not node or node.GetNumberOfControlPoints() == 0: return None
        pos = [0, 0, 0]
        node.GetNthControlPointPositionWorld(0, pos)
        return np.array(pos)


    def pick_gonion_outer(self, Me, Co, mand_pd, O_msp, N_msp, side_label, target_angle_deg, ratio=2.0):
        # 1. Tính toán khoảng cách lý thuyết
        Y = np.linalg.norm(Co - Me)
        alpha_rad = math.radians(target_angle_deg)
        denom = 1.0 + ratio**2 - 2.0 * ratio * math.cos(alpha_rad)
        
        if denom <= 1e-12: raise ValueError("Thông số góc không hợp lệ.")
        
        d = Y / math.sqrt(denom) # Khoảng cách Co - Go
        L = ratio * d            # Khoảng cách Me - Go

        # 2. Tìm tâm và vector của đường tròn giao tuyến 2 mặt cầu
        u = (Me - Co) / Y 
        a = (d**2 - L**2 + Y**2) / (2.0 * Y)
        P0 = Co + a * u

        # 3. Cắt xương bằng mặt phẳng (P0, normal=u)
        plane = vtk.vtkPlane()
        plane.SetOrigin(P0)
        plane.SetNormal(u)

        cutter = vtk.vtkCutter()
        cutter.SetInputData(mand_pd)
        cutter.SetCutFunction(plane)
        cutter.Update()
        
        cutPoly = cutter.GetOutput()
        if cutPoly.GetNumberOfPoints() == 0:
            raise ValueError(f"[{side_label}] Không tìm thấy giao điểm trên xương (vết cắt rỗng).")

        # 4. Lấy tất cả các điểm trên vết cắt (Candidates)
        points = vtk.util.numpy_support.vtk_to_numpy(cutPoly.GetPoints().GetData())
        
        # Vector từ các điểm candidate đến Co và Me
        vec_P_Co = Co - points  # (N, 3)
        vec_P_Me = Me - points  # (N, 3)

        # Tính độ dài các vector (Norm)
        norm_P_Co = np.linalg.norm(vec_P_Co, axis=1)
        norm_P_Me = np.linalg.norm(vec_P_Me, axis=1)

        mask_valid = (norm_P_Co > 1e-6) & (norm_P_Me > 1e-6)
        points = points[mask_valid]
        vec_P_Co = vec_P_Co[mask_valid]
        vec_P_Me = vec_P_Me[mask_valid]
        norm_P_Co = norm_P_Co[mask_valid]
        norm_P_Me = norm_P_Me[mask_valid]

        dot_product = np.sum(vec_P_Co * vec_P_Me, axis=1)
        cosine_angles = dot_product / (norm_P_Co * norm_P_Me)
        cosine_angles = np.clip(cosine_angles, -1.0, 1.0)
        angles_deg = np.degrees(np.arccos(cosine_angles))

        # 5. Chọn điểm tối ưu (Score function)
        angle_diff = np.abs(angles_deg - target_angle_deg)
        
        lat_dist = np.dot(points - O_msp, N_msp)
        side_sign_Co = np.sign(np.dot(Co - O_msp, N_msp))
        wrong_side_penalty = np.where(np.sign(lat_dist) != side_sign_Co, 1000.0, 0.0)

        z_values = points[:, 2]
        z_score = (z_values - np.min(z_values)) / (np.ptp(z_values) + 1e-6) * 5.0 
        
        final_scores = angle_diff + wrong_side_penalty + z_score
        best_idx = np.argmin(final_scores)
        
        return points[best_idx]

    def run_step_3_calculate_go(self,target_angle_deg=127.0):
        if self.msp_origin is None: raise ValueError("Chưa có MSP. Chạy B1 trước.")
        
        pMe = self.get_pos(slicer.util.getNode('Me'))
        pCoR = self.get_pos(slicer.util.getNode('CoR'))
        pCoL = self.get_pos(slicer.util.getNode('CoL'))
        pGoR_old = self.get_pos(slicer.util.getNode('GoR'))
        pGoL_old = self.get_pos(slicer.util.getNode('GoL'))




        mand_pd = self.ensure_normals(slicer.util.getNode('Mandible').GetPolyData())
        results = {}

        if pCoR is not None:
            try:
                goR = self.pick_gonion_outer(pMe, pCoR, mand_pd, self.msp_origin, self.msp_normal, 'R', target_angle_deg, ratio=2.0)
                self.create_fiducial_node("GoR_N", goR, color=(0,1,0))
                results['R'] = self.calculate_angle_deg(pCoR, goR, pMe)
                self.create_angle_node("Angle_CoR_GoR_Me", pCoR, pGoR_old, pMe)
                self.create_angle_node("Angle_CoR_GoR_N_Me", pCoR, goR, pMe)
            except Exception as e: print(f"Lỗi GoR: {e}")

        if pCoL is not None:
            try:
                goL = self.pick_gonion_outer(pMe, pCoL, mand_pd, self.msp_origin, self.msp_normal, 'L', target_angle_deg, ratio=2.0)
                self.create_fiducial_node("GoL_N", goL, color=(0,1,0))
                results['L'] = self.calculate_angle_deg(pCoL, goL, pMe)
                self.create_angle_node("Angle_CoL_GoL_Me", pCoL, pGoL_old, pMe)
                self.create_angle_node("Angle_CoL_GoL_N_Me", pCoL, goL, pMe)
            except Exception as e: print(f"Lỗi GoL: {e}")

        return results

    # --------------------------------------------------------------------------
    # BƯỚC 3: TẠO SHEET RIBBON & CẮT V-LINE
    # --------------------------------------------------------------------------
    def run_step_4_create_sheets_and_cut(self, mandibleNode, yaw_degrees=45.0, curveNode=None):
        
        # NOTE: Logic này đã thay thế hoàn toàn logic tạo ribbon đối xứng cũ.
        
        if self.msp_origin is None or self.msp_normal is None:
            raise ValueError("Thiếu dữ liệu MSP. Hãy chạy lại bước 1.")

        if not curveNode:
            raise ValueError("Chưa chọn đường cong (Curve).")

        print("\n=== BẮT ĐẦU TẠO SHEET (BISHOP FRAME) & CẮT XƯƠNG ===")

        # ==== CẤU HÌNH BISHOP FRAME ====
        SAMPLES     = 420
        LAT_OUT_MM  = 25.0      # Độ rộng ribbon phía ngoài (Lateral Out)
        MED_IN_MM   = 45.0      # Độ rộng ribbon phía trong/cắt xương (Medial In)
        END_EXT_MM  = 60.0      # Kéo dài đầu/đuôi OC

        O_msp = self.msp_origin
        N_msp = self.msp_normal
        
        # 1. Chuẩn bị đường cong (Resample + Extend)
        P0 = []
        n = curveNode.GetNumberOfControlPoints()
        if n < 2: raise ValueError("OC cần ≥2 điểm.")
        for i in range(n):
            p = [0.0]*3
            curveNode.GetNthControlPointPosition(i, p) 
            P0.append(np.array(p))
        P0 = np.array(P0)

        P = self.resample_cardinal(P0, SAMPLES)
        P = self.extend_polyline(P, END_EXT_MM)
        
        # 2. Bishop frame + hướng nghiêng
        U, V, T = self.bishop_frame(P, O_msp, N_msp)
        
        # NGHIÊNG TỪ NGOÀI → VỀ PHÍA TRONG
        yaw = -math.radians(yaw_degrees) 
        Uo  = np.cos(yaw)*U + np.sin(yaw)*V

        # 3. Tạo Sheet (tường) đầy đủ, chưa bị cắt bởi MSP
        sheet_full_pd = self.build_sheet_polydata(P, Uo, LAT_OUT_MM, MED_IN_MM)
        

        # 4. Xác định hướng cắt theo MSP (Giữ lại phần sheet ở cùng phía với đường cong)
        med_d     = float(np.median(np.dot(P - O_msp.reshape(1,3), N_msp)))
        keep_sign = +1 if med_d >= 0 else -1

        # 5. TẠO RIBBON PHẢI (cut_1) - CLIP SHEET ĐẦY ĐỦ
        ribbon_R_pd = None
        try:
            print("Đang tạo Sheet Phải (cut_1) bằng cách Clip...")
            # Giữ lại phần sheet_full_pd nằm ở cùng phía với đường cong (Phải/Gốc)
            ribbon_R_pd = self.clip_by_plane(sheet_full_pd, O_msp, N_msp, keep_sign=keep_sign)
            ribbon_R_pd = self.ensure_normals(ribbon_R_pd)
            
            self.create_model_node("Ribbon_R", ribbon_R_pd, color=(0.2, 0.8, 1.0), opacity=1)
            self.create_model_node("cut_1", ribbon_R_pd, visibility=False)
        except Exception as e:
            print(f"Lỗi tạo cut_1: {e}")
            ribbon_R_pd = None
            

        # 6. TẠO RIBBON TRÁI (cut_2) - MIRROR/CLIP
        # --- 6. TẠO RIBBON TRÁI (cut_2) - TƯƠNG TỰ cut_1, KHÔNG QUA MIRROR ---
        ribbon_L_pd = None
        curveNodeL = None
        try:
            curveNodeL = slicer.util.getNode('OC_Mirror')
        except:
            # Nếu không tìm thấy cũng không sao, chỉ in thông báo
            print("Thông báo: Không tìm thấy node 'OC_Mirror', bỏ qua cắt bên trái.")
        # Giả sử bạn truyền thêm curveNodeL vào hàm, nếu không có thì có thể dùng curveNode2
        if 'curveNodeL' in locals() and curveNodeL: 
            try:
                print("Đang tạo Sheet Trái (cut_2) bằng tính toán Bishop độc lập...")
                
                # A. Tính toán hình học cho bên Trái (Quy trình lặp lại y hệt cut_1)
                P0_L = []
                for i in range(curveNodeL.GetNumberOfControlPoints()):
                    p = [0.0]*3
                    curveNodeL.GetNthControlPointPosition(i, p) 
                    P0_L.append(np.array(p))
                
                P_L = self.resample_cardinal(np.array(P0_L), SAMPLES)
                P_L = self.extend_polyline(P_L, END_EXT_MM)
                U_L, V_L, T_L = self.bishop_frame(P_L, O_msp, N_msp)
                
                # Nghiêng (Lưu ý: yaw có thể cần đảo dấu tùy theo hướng vector U,V bên trái)
                yaw_L = math.radians(yaw_degrees) 
                Uo_L  = np.cos(yaw_L)*U_L + np.sin(yaw_L)*V_L
                
                sheet_L_full = self.build_sheet_polydata(P_L, Uo_L, LAT_OUT_MM, MED_IN_MM)
                
                # B. Clip theo MSP (Giữ bên trái)
                med_d_L = float(np.median(np.dot(P_L - O_msp.reshape(1,3), N_msp)))
                keep_sign_L = +1 if med_d_L >= 0 else -1
                
                ribbon_L_pd = self.clip_by_plane(sheet_L_full, O_msp, N_msp, keep_sign=keep_sign_L)
                ribbon_L_pd = self.ensure_normals(ribbon_L_pd)
                
                self.create_model_node("Ribbon_L", ribbon_L_pd, color=(1.0, 0.6, 0.6), opacity=1)
                self.create_model_node("cut_2", ribbon_L_pd, visibility=False)

            except Exception as e:
                print(f"Lỗi tạo cut_2 độc lập: {e}")
                ribbon_L_pd = None


        # 7. TIẾN HÀNH CẮT BOOLEAN
        # Ưu tiên Mandible_Body (sau khi đã cắt genio)
        mand_node_to_cut = mandibleNode 
        try:
            temp_node = slicer.util.getNode("Mandible_Body")
            if temp_node:
                mand_node_to_cut = temp_node
                print("Đang cắt V-Line trên 'Mandible_Body' (sau Genioplasty)...")
            else:
                print("Không tìm thấy 'Mandible_Body'. Đang cắt trên xương gốc.")
        except slicer.util.MRMLNodeNotFoundException:
            print("Không tìm thấy 'Mandible_Body'. Đang cắt trên xương gốc.")
            pass

        mand_pd = self.ensure_normals(mand_node_to_cut.GetPolyData())
        bone_R_pd = None
        bone_L_pd = None
        temp_mand_after_right = mand_pd  # Giữ mô hình gốc nếu không cắt phải
        temp_mand_after_left = mand_pd   # Giữ mô hình gốc nếu không cắt trái
        mand_final = mand_pd

        # --- 1. CẮT BÊN PHẢI (TRÊN MÔ HÌNH GỐC) ---
        if ribbon_R_pd:
            try:
                print("Đang cắt bên phải trên mô hình gốc...")
                # Lấy phần đã cắt (bone_R_pd) và phần còn lại (Trung tâm + Trái)
                bone_R_pd, temp_mand_after_right = self.split_bone_by_sheet(
                    mand_pd, ribbon_R_pd, self.msp_origin, self.msp_normal
                )
            except Exception as e:
                print("Lỗi cắt phải:", e)

        # --- 2. CẮT BÊN TRÁI (TRÊN MÔ HÌNH GỐC) ---
        if ribbon_L_pd:
            try:
                print("Đang cắt bên trái trên mô hình gốc...")
                # Lấy phần đã cắt (bone_L_pd) và phần còn lại (Trung tâm + Phải)
                # CHÚ Ý: Vẫn dùng mand_pd (Mô hình gốc)
                bone_L_pd, temp_mand_after_left = self.split_bone_by_sheet(
                    mand_pd, ribbon_L_pd, self.msp_origin, self.msp_normal
                )
            except Exception as e:
                print("Lỗi cắt trái:", e)


        if bone_R_pd:
            print("Tạo node cho phần xương hàm bên phải (bone_R_pd)")
            try:
                # Tùy chỉnh màu sắc để dễ phân biệt, ví dụ: Đỏ
                self.create_model_node("bone_R_pd", bone_R_pd, color=(1.0, 0.0, 0.0))
                self.create_model_node("temp_mand_after_right", temp_mand_after_right, color=(1.0, 0.0, 0.0))
            except Exception as e:
                print("Lỗi tạo node phải:", e)

        # 4.2. Node Xương Hàm Bên Trái đã cắt
        if bone_L_pd:
            print("Tạo node cho phần xương hàm bên trái (bone_L_pd)")
            try:
                # Tùy chỉnh màu sắc, ví dụ: Xanh lam
                self.create_model_node("bone_L_pd", bone_L_pd, color=(0.0, 0.0, 1.0))
                self.create_model_node("temp_mand_after_left", temp_mand_after_left, color=(1.0, 0.0, 0.0))
            except Exception as e:
                print("Lỗi tạo node trái:", e)

        # --- 3. KẾT HỢP (LẤY PHẦN TRUNG TÂM) ---

        # if ribbon_R_pd and ribbon_L_pd:
        #     # Nếu có cả hai ribbon, dùng phép GIAO (Intersection)
        #     print("Thực hiện phép giao (Intersection) để lấy phần trung tâm...")
            
        #     # Bạn cần một hàm để thực hiện phép GIAO (Boolean Intersection)
        #     try:
        #         # Phần giao của (Trung tâm + Trái) và (Trung tâm + Phải) chính là Phần Trung Tâm
        #         mand_final = self.intersect_polydata(temp_mand_after_right, temp_mand_after_left)
        #     except Exception as e:
        #         print("Lỗi phép giao (Intersection):", e)
        #         # Xử lý lỗi (ví dụ: dùng tạm kết quả sau cắt phải)
        #         mand_final = temp_mand_after_right         
        # elif ribbon_R_pd:
        #     # Chỉ cắt phải, phần trung tâm là phần còn lại sau cắt phải
        #     mand_final = temp_mand_after_right
        # elif ribbon_L_pd:
        #     # Chỉ cắt trái, phần trung tâm là phần còn lại sau cắt trái
        #     mand_final = temp_mand_after_left    
        # else:
        #     # Không có ribbon nào
        #     mand_final = mand_pd

        # Kết quả:
        # bone_R_pd: Phần xương bên phải (đã cắt)
        # bone_L_pd: Phần xương bên trái (đã cắt)
        # mand_final: Phần xương trung tâm (còn lại)

        
        def make_watertight_solid(poly, spacing=0.5, smooth_iterations=100):
            """
            Làm kín polydata hở thành khối đặc (watertight) + làm mịn mạnh.
            """

            if poly is None or poly.GetNumberOfPoints() == 0 or poly.GetNumberOfCells() == 0:
                return None

            # -----------------------------
            # 1. Raster hóa poly thành ảnh
            # -----------------------------
            bounds = [0]*6
            poly.GetBounds(bounds)

            img = vtk.vtkImageData()
            img.SetSpacing(spacing, spacing, spacing)
            img.SetDimensions(
                max(2, int((bounds[1]-bounds[0])/spacing)+10),
                max(2, int((bounds[3]-bounds[2])/spacing)+10),
                max(2, int((bounds[5]-bounds[4])/spacing)+10)
            )
            img.SetOrigin(bounds[0]-spacing*5, bounds[2]-spacing*5, bounds[4]-spacing*5)
            img.AllocateScalars(vtk.VTK_UNSIGNED_CHAR, 1)

            # fill = 0
            img.GetPointData().GetScalars().Fill(0)

            # Raster polydata vào ảnh
            pol2stenc = vtk.vtkPolyDataToImageStencil()
            pol2stenc.SetInputData(poly)
            pol2stenc.SetOutputOrigin(img.GetOrigin())
            pol2stenc.SetOutputSpacing(img.GetSpacing())
            pol2stenc.SetOutputWholeExtent(img.GetExtent())
            pol2stenc.Update()

            stenc = vtk.vtkImageStencil()
            stenc.SetInputData(img)
            stenc.SetStencilConnection(pol2stenc.GetOutputPort())
            stenc.ReverseStencilOn()
            stenc.SetBackgroundValue(1)
            stenc.Update()

            # ----------------------------------------
            # 2. Marching Cubes → mesh kín
            # ----------------------------------------
            mc = vtk.vtkMarchingCubes()
            mc.SetInputData(stenc.GetOutput())
            mc.SetValue(0, 0.5)
            mc.Update()
            solid = mc.GetOutput()

            # ----------------------------------------
            # 3. Clean để tránh lỗi topology
            # ----------------------------------------
            clean = vtk.vtkCleanPolyData()
            clean.SetInputData(solid)
            clean.PointMergingOn()
            clean.Update()
            solid = clean.GetOutput()

            # ----------------------------------------
            # 4. Decimate (giảm tam giác nhưng giữ shape)
            # ----------------------------------------
            deci = vtk.vtkDecimatePro()
            deci.SetInputData(solid)
            deci.SetTargetReduction(0.3)  # giảm 30%
            deci.PreserveTopologyOn()     # không làm thủng mesh
            deci.Update()
            solid = deci.GetOutput()

            # ----------------------------------------
            # 5. Smooth mạnh bằng WindowedSinc
            # ----------------------------------------
            smooth = vtk.vtkWindowedSincPolyDataFilter()
            smooth.SetInputData(solid)
            smooth.SetNumberOfIterations(smooth_iterations)
            smooth.SetPassBand(0.01)      # mượt mạnh
            smooth.FeatureEdgeSmoothingOff()
            smooth.BoundarySmoothingOn()
            smooth.NonManifoldSmoothingOn()
            smooth.NormalizeCoordinatesOn()
            smooth.Update()

            return smooth.GetOutput()

    
        bone_R_pd = make_watertight_solid(bone_R_pd)
        bone_L_pd = make_watertight_solid(bone_L_pd)

        # 9. TẠO NODE TRONG SCENE
        if bone_R_pd:
            self.create_model_node("bone_1", bone_R_pd, color=(1.0, 0.9, 0.5), opacity=1)

        if bone_L_pd:
            self.create_model_node("bone_2", bone_L_pd, color=(1.0, 0.9, 0.5), opacity=1)

        # Gom kết quả sau khi cắt cả 2 bên (trái & phải) thành temp_mand_after_right_left, làm kín như bone_1 & bone_2
        mand_after_both = None
        if ribbon_R_pd and ribbon_L_pd:
            try:
                _, mand_after_both = self.split_bone_by_sheet(
                    temp_mand_after_right, ribbon_L_pd, self.msp_origin, self.msp_normal
                )
            except Exception as e:
                print("Lỗi cắt gộp 2 bên (temp_mand_after_right_left):", e)
                mand_after_both = temp_mand_after_right
        elif ribbon_R_pd:
            mand_after_both = temp_mand_after_right
        elif ribbon_L_pd:
            mand_after_both = temp_mand_after_left

        if mand_after_both:
            mand_after_both = make_watertight_solid(mand_after_both)
            if mand_after_both:
                self.create_model_node("temp_mand_after_right_left", mand_after_both, color=(0.9, 0.9, 0.9), opacity=1)

        # if mand_final:
        #     self.create_model_node("mandible_final", mand_final, color=(0.9, 0.9, 0.9), opacity=1.0)
            
        print("=== KẾT THÚC BƯỚC 3 ===")
   # --------------------------------------------------------------------------
    # BƯỚC 3b: GENIOPLASTY - CẮT NGANG & TRƯỢT CẰM
    # --------------------------------------------------------------------------

    def flip_polydata(self, poly):
        """Lật úp polydata bằng FlipAlongAxis."""
        tf = vtk.vtkTransform()
        tf.Scale(1, -1, 1)   # lật theo trục Y (theo Slicer)

        tfF = vtk.vtkTransformPolyDataFilter()
        tfF.SetInputData(poly)
        tfF.SetTransform(tf)
        tfF.Update()

        # Fix normals
        n = vtk.vtkPolyDataNormals()
        n.SetInputData(tfF.GetOutput())
        n.AutoOrientNormalsOn()
        n.ConsistencyOn()
        n.SplittingOff()
        n.ComputePointNormalsOn()
        n.Update()

        return n.GetOutput()

    def init_genio_plane(self, meNode=None):
        """
        Tạo mặt phẳng cắt ngang (Horizontal Osteotomy) phía trên điểm Me.
        """
        planeName = "Genio_Cut_Plane"
        
        # 1. Xác định vị trí tâm mặt cắt
        center = [0, 0, 0]
        if meNode:
            # Lấy toạ độ điểm Me
            meNode.GetNthControlPointPositionWorld(0, center)
            
            # --- TÙY CHỈNH VỊ TRÍ MẶC ĐỊNH ---
            # Dịch lên trên điểm Me khoảng 12mm (để giữ lại phần chóp cằm)
            # Dịch ra sau 5mm để mặt phẳng nằm giữa xương
            center[2] += 12.0  # Superior (Lên trên)
            center[1] += 5.0   # Posterior (Ra sau)
        else:
            # Vị trí fallback nếu chưa chọn điểm Me
            center = [0, -60, -50]

        # 2. Xác định hướng mặt cắt (Pháp tuyến)
        # Để cắt kiểu trượt (Sliding), mặt phẳng thường hơi nghiêng: 
        # Thấp ở phía trước, cao ở phía sau (hoặc gần như nằm ngang).
        # Normal vector (x, y, z) = (0, -0.3, 1.0) tạo góc nghiêng nhẹ đẹp.
        normal = [0.0, -0.3, 1.0] 
        
        # Chuẩn hóa vector
        norm_len = np.linalg.norm(normal)
        normal = [n/norm_len for n in normal]

        # 3. Tạo Node Mặt phẳng để bạn chỉnh sửa
        self.create_markups_plane(planeName, center, normal, size=(60, 50))
        
        print(f"✅ Đã tạo mặt phẳng '{planeName}'. Hãy xoay chỉnh trong 3D View để đường cắt nằm dưới chân răng.")
        slicer.util.selectModule("Markups")

    def create_cut_plane_sheet(self, center, normal, size=80.0, thickness=1.0):
        """
        Tạo một vtkPolyData là một tấm phẳng hoặc hộp mỏng để làm sheet cắt.
        center: [x,y,z]
        normal: [nx,ny,nz]
        size: bán kính cạnh
        thickness: độ dày tấm (quan trọng để boolean ổn định)
        """
        center = np.array(center, dtype=float)
        normal = np.array(normal, dtype=float)
        n = normal / np.linalg.norm(normal)

        # tạo 2 vector vuông góc
        arbitrary = np.array([1.0, 0.0, 0.0])
        if abs(np.dot(arbitrary, n)) > 0.9:
            arbitrary = np.array([0.0, 1.0, 0.0])

        v1 = np.cross(n, arbitrary)
        v1 /= np.linalg.norm(v1)

        v2 = np.cross(n, v1)
        v2 /= np.linalg.norm(v2)

        half = size
        # 4 điểm mặt trên
        p0 = center + v1*half + v2*half
        p1 = center - v1*half + v2*half
        p2 = center - v1*half - v2*half
        p3 = center + v1*half - v2*half

        # offset 2 mặt theo thickness
        t = thickness / 2.0
        p0a = p0 + n*t
        p1a = p1 + n*t
        p2a = p2 + n*t
        p3a = p3 + n*t

        p0b = p0 - n*t
        p1b = p1 - n*t
        p2b = p2 - n*t
        p3b = p3 - n*t

        points = vtk.vtkPoints()
        for p in (p0a, p1a, p2a, p3a, p0b, p1b, p2b, p3b):
            points.InsertNextPoint(p)

        faces = vtk.vtkCellArray()
        quads = [
            (0,1,2,3),  # mặt trên
            (4,5,6,7),  # mặt dưới
            (0,1,5,4),
            (1,2,6,5),
            (2,3,7,6),
            (3,0,4,7),
        ]

        for f in quads:
            faces.InsertNextCell(4)
            for idx in f:
                faces.InsertCellPoint(idx)

        pd = vtk.vtkPolyData()
        pd.SetPoints(points)
        pd.SetPolys(faces)

        return pd



    def run_genioplasty_cut(self, boneNode, plane_name="Genio_Cut_Plane", nodeMe=None):
        """
        Thực hiện cắt rời cằm, đóng nắp và gắn vào thanh trượt.
        """
        # 1. KIỂM TRA ĐẦU VÀO
        if not boneNode:
            raise ValueError("Chưa chọn xương hàm (boneNode is None)!")
        
        try:
            planeNode = slicer.util.getNode(plane_name)
        except slicer.util.MRMLNodeNotFoundException:
            # Nếu không tìm thấy plane, thử tạo mặc định hoặc báo lỗi
            raise ValueError(f"Chưa có mặt phẳng cắt '{plane_name}'. Hãy chạy B2.1 trước!")

        print(f"🔪 Đang cắt '{boneNode.GetName()}' theo mặt phẳng '{plane_name}'...")

        # 2. ẨN CÁC PHẦN THỪA (RÁC TỪ CÁC BƯỚC TRƯỚC)
        for trash in ["bone_1", "bone_2", "Ribbon_R", "Ribbon_L", "cut_1", "cut_2"]:
            try:
                n = slicer.util.getNode(trash)
                if n: n.GetDisplayNode().SetVisibility(False)
            except: pass

        # 3. LẤY THÔNG SỐ MẶT PHẲNG
        planeNormal = [0.0]*3; planeOrigin = [0.0]*3
        planeNode.GetNormalWorld(planeNormal)
        planeNode.GetOriginWorld(planeOrigin)

        # Tạo 2 mặt phẳng đối nhau để cắt lấy 2 phần
        planeUpper = vtk.vtkPlane()
        planeUpper.SetNormal(planeNormal); planeUpper.SetOrigin(planeOrigin)
        
        planeLower = vtk.vtkPlane()
        planeLower.SetNormal([-n for n in planeNormal]); planeLower.SetOrigin(planeOrigin)

        planesBody = vtk.vtkPlaneCollection(); planesBody.AddItem(planeUpper)
        planesChin = vtk.vtkPlaneCollection(); planesChin.AddItem(planeLower)

        # 4. XỬ LÝ LƯỚI (Triangulate & Normals)
        triFilter = vtk.vtkTriangleFilter()
        triFilter.SetInputData(boneNode.GetPolyData())
        triFilter.Update()

        normFilter = vtk.vtkPolyDataNormals()
        normFilter.SetInputData(triFilter.GetOutput())
        normFilter.AutoOrientNormalsOn(); normFilter.ConsistencyOn(); normFilter.SplittingOff()
        normFilter.Update()
        cleanInput = normFilter.GetOutput()

        # 5. HÀM CẮT & ĐÓNG NẮP (Cut & Cap)
        def perform_cut(poly, planes):
            clipper = vtk.vtkClipClosedSurface()
            clipper.SetInputData(poly)
            clipper.SetClippingPlanes(planes)
            clipper.SetGenerateFaces(True) # Tạo nắp đóng kín lỗ hổng
            clipper.SetScalarModeToLabels()
            clipper.Update()
            return clipper.GetOutput()
        
        def extract_largest_region(poly):
            conn = vtk.vtkConnectivityFilter()
            conn.SetInputData(poly)
            conn.SetExtractionModeToLargestRegion()
            conn.Update()
            return conn.GetOutput()

        bodyPoly_raw = perform_cut(cleanInput, planesBody)
        chinPoly_raw = perform_cut(cleanInput, planesChin)

        # Lấy mảnh lớn nhất
        bodyPoly = extract_largest_region(bodyPoly_raw)
        chinPoly = extract_largest_region(chinPoly_raw)

        # Kiểm tra lỗi cắt hụt
        if chinPoly.GetNumberOfPoints() == 0:
            raise ValueError("Không cắt được mảnh cằm nào! Hãy di chuyển mặt phẳng cắt xuống thấp hơn.")

        # 6. HIỂN THỊ KẾT QUẢ
        boneNode.GetDisplayNode().SetVisibility(False)
        planeNode.GetDisplayNode().SetVisibility(False)

        # Node Thân hàm (Cố định)
        bodyNode = self.create_model_node("Mandible_Body", bodyPoly, color=(0.95, 0.9, 0.8))
        bodyNode.GetDisplayNode().SetBackfaceCulling(0)

        # Node Cằm (Di động)
        chinNode = self.create_model_node("Chin_Fragment", chinPoly, color=(1.0, 0.6, 0.6))
        chinNode.GetDisplayNode().SetBackfaceCulling(0)

        # 7. TẠO THANH TRƯỢT (SLIDER) & GẮN ĐIỂM ME
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode("Genio_Slider"))
        except: pass

        transformNode = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLLinearTransformNode")
        transformNode.SetName("Genio_Slider")
        transformNode.CreateDefaultDisplayNodes()
        
        # Gắn xương Cằm vào Transform
        chinNode.SetAndObserveTransformNodeID(transformNode.GetID())

        # Gắn điểm Me vào Transform (để điểm chạy theo khi kéo)
        if nodeMe:
            nodeMe.SetAndObserveTransformNodeID(transformNode.GetID())

        # Hiển thị Widget điều khiển
        dn = transformNode.GetDisplayNode()
        if dn: dn.SetEditorVisibility(True)
        
        print("✅ Genioplasty hoàn tất.")
        slicer.util.selectModule("Transforms")
    # --------------------------------------------------------------------------
    # BƯỚC 4: TẠO MÁNG BAND GUIDE
    # --------------------------------------------------------------------------
 

    def run_step_4_create_guides_robust(self, mandibleNode):
        CLEARANCE_MM = 0.2
        SHELL_MM     = 2.0
        GUIDE_HEIGHT = 18.0
        
        if not mandibleNode: raise ValueError("Không tìm thấy model xương gốc.")
            
        if slicer.util.getNodes("cut_1") and slicer.util.getNodes("CoR"):
            self.create_band_guide_on_bone(mandibleNode, "cut_1", "guide_bone_1", "CoR", 
                                           CLEARANCE_MM, SHELL_MM, GUIDE_HEIGHT)
        
        if slicer.util.getNodes("cut_2") and slicer.util.getNodes("CoL"):
            self.create_band_guide_on_bone(mandibleNode, "cut_2", "guide_bone_2", "CoL", 
                                           CLEARANCE_MM, SHELL_MM, GUIDE_HEIGHT)

    def create_band_guide_on_bone(self, boneNode, cutName, guideName, upLandmarkName, 
                                  clearance=0.2, thickness=2.0, height=15.0):
        bonePD = self.ensure_normals(boneNode.GetPolyData())
        cutNode = slicer.util.getNode(cutName)
        cutPD = self.ensure_normals(cutNode.GetPolyData())
        pUp = self.get_pos(slicer.util.getNode(upLandmarkName))
        
        # Bounds Optimization
        bounds = [0]*6; cutPD.GetBounds(bounds)
        margin = height + 10.0
        bounds = [bounds[0]-margin, bounds[1]+margin, bounds[2]-margin, bounds[3]+margin, bounds[4]-margin, bounds[5]+margin]
        
        # Distance & Shell
        impBone = vtk.vtkImplicitPolyDataDistance(); impBone.SetInput(bonePD)
        res = 0.4; dim = [int((bounds[1]-bounds[0])/res), int((bounds[3]-bounds[2])/res), int((bounds[5]-bounds[4])/res)]
        
        sample = vtk.vtkSampleFunction(); sample.SetImplicitFunction(impBone); sample.SetModelBounds(bounds); sample.SetSampleDimensions(dim); sample.ComputeNormalsOff()
        thresh = vtk.vtkImageThreshold(); thresh.SetInputConnection(sample.GetOutputPort())
        thresh.ThresholdBetween(clearance, clearance + thickness); thresh.SetInValue(1); thresh.SetOutValue(0); thresh.SetOutputScalarTypeToUnsignedChar()
        
        mc = vtk.vtkDiscreteMarchingCubes(); mc.SetInputConnection(thresh.GetOutputPort()); mc.SetValue(0, 1); mc.Update()
        smoother = vtk.vtkWindowedSincPolyDataFilter(); smoother.SetInputConnection(mc.GetOutputPort()); smoother.SetNumberOfIterations(10); smoother.NormalizeCoordinatesOn(); smoother.Update()
        shellPD = smoother.GetOutput()
        
        if shellPD.GetNumberOfPoints() == 0: return

        # Clip by Cut Sheet
        impCut = vtk.vtkImplicitPolyDataDistance(); impCut.SetInput(cutPD)
        dist_up = impCut.EvaluateFunction(pUp)
        sign_up = 1.0 if dist_up >= 0 else -1.0
        
        # Clip 1: Giữ phần "Trên"
        clipper1 = vtk.vtkClipPolyData(); clipper1.SetInputData(shellPD); clipper1.SetClipFunction(impCut); clipper1.SetValue(0.0)
        if sign_up > 0: clipper1.InsideOutOn()
        else: clipper1.InsideOutOff()
        clipper1.Update()
        
        # Clip 2: Giới hạn chiều cao
        clipper2 = vtk.vtkClipPolyData(); clipper2.SetInputData(clipper1.GetOutput()); clipper2.SetClipFunction(impCut)
        cut_value = height if sign_up > 0 else -height
        clipper2.SetValue(cut_value)
        if sign_up > 0: clipper2.InsideOutOff()
        else: clipper2.InsideOutOn()
        clipper2.Update()
        bandShell = clipper2.GetOutput()
        
        # Clip 3: Giữ mặt ngoài (Lateral) bằng MSP
        if self.msp_origin is not None:
            planeMSP = vtk.vtkPlane(); planeMSP.SetOrigin(self.msp_origin); planeMSP.SetNormal(self.msp_normal)
            vec_lat = pUp - self.msp_origin
            keep_pos = (np.dot(vec_lat, self.msp_normal) >= 0)
            
            clipper3 = vtk.vtkClipPolyData(); clipper3.SetInputData(bandShell); clipper3.SetClipFunction(planeMSP)
            if keep_pos: clipper3.InsideOutOn()
            else: clipper3.InsideOutOff()
            clipper3.Update()
            finalShell = clipper3.GetOutput()
        else: finalShell = bandShell

        # Clean
        clean = vtk.vtkCleanPolyData(); clean.SetInputData(finalShell); clean.Update()
        conn = vtk.vtkPolyDataConnectivityFilter(); conn.SetInputConnection(clean.GetOutputPort()); conn.SetExtractionModeToLargestRegion(); conn.Update()
        self.create_model_node(guideName, conn.GetOutput(), color=(0.6, 1.0, 0.6), opacity=1.0)

    def mirror_points_array(self, points, plane_org, plane_norm):
        mirrored = []; n = np.array(plane_norm); o = np.array(plane_org)
        for p in points:
            p_arr = np.array(p)
            mirrored.append(p_arr - 2 * np.dot(p_arr - o, n) * n)
        return np.array(mirrored)

    def plane_from_three_points(self, p1, p2, p3):
        n = np.cross(p2-p1, p3-p1); n /= np.linalg.norm(n)
        return (p1+p2+p3)/3.0, n

    def fit_plane_svd(self, points):
        pts = np.array(points); c = np.mean(pts, axis=0)
        _, _, vh = np.linalg.svd(pts - c)
        return c, vh[2, :]

    def create_markups_plane(self, name, o, n, size):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        p = slicer.mrmlScene.AddNewNodeByClass('vtkMRMLMarkupsPlaneNode', name)
        p.SetOriginWorld(o); p.SetNormalWorld(n); p.SetSize(*size)

    def mirror_model(self, src, o, n, suffix):
        if not src: return None
        nn = np.array(n).reshape(3,1); oo = np.array(o).reshape(3,1)
        R = np.eye(3) - 2 * np.dot(nn, nn.T); t = 2 * np.dot(nn.T, oo) * nn
        m = vtk.vtkMatrix4x4()
        for r in range(3):
            for c in range(3): m.SetElement(r, c, float(R[r, c]))
            m.SetElement(r, 3, float(t[r, 0]))
        cloned = slicer.mrmlScene.CopyNode(src); cloned.SetName(src.GetName() + suffix)
        trans = vtk.vtkTransform(); trans.SetMatrix(m)
        pdf = vtk.vtkTransformPolyDataFilter(); pdf.SetInputData(cloned.GetPolyData()); pdf.SetTransform(trans); pdf.Update()
        cloned.SetAndObservePolyData(pdf.GetOutput())
        if cloned.GetDisplayNode(): cloned.GetDisplayNode().SetOpacity(0.5); cloned.GetDisplayNode().SetColor(1, 1, 0)
        return cloned

    def ensure_normals(self, pd):
        n=vtk.vtkPolyDataNormals(); n.SetInputData(pd); n.ConsistencyOn(); n.SplittingOff(); n.AutoOrientNormalsOn(); n.Update()
        return n.GetOutput()

    def create_model_node(self, name, pd, color=(1,1,1), opacity=1.0, visibility=True):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        n = slicer.modules.models.logic().AddModel(pd); n.SetName(name)
        dn = n.GetDisplayNode()
        dn.SetColor(color); dn.SetOpacity(opacity); dn.SetVisibility(visibility); dn.SetBackfaceCulling(0)
        return n

    def split_bone_by_sheet(self, bone, sheet, msp_o, msp_n):
        imp=vtk.vtkImplicitPolyDataDistance(); imp.SetInput(sheet)
        c=vtk.vtkClipPolyData(); c.SetInputData(bone); c.SetClipFunction(imp); c.SetValue(0)
        c.InsideOutOff(); c.Update(); p1=self.keep_largest_island(c.GetOutput())
        c.InsideOutOn(); c.Update(); p2=self.keep_largest_island(c.GetOutput())

        # Đóng nắp mặt cắt bằng chính phần sheet nằm bên trong bone
        imp_bone = vtk.vtkImplicitPolyDataDistance()
        imp_bone.SetInput(bone)
        cap_clip = vtk.vtkClipPolyData()
        cap_clip.SetInputData(sheet)
        cap_clip.SetClipFunction(imp_bone)
        cap_clip.SetValue(0)
        cap_clip.InsideOutOn()
        cap_clip.Update()
        cap_pd = cap_clip.GetOutput()

        def cap_fragment(frag):
            if cap_pd and cap_pd.GetNumberOfPoints() > 0 and frag and frag.GetNumberOfPoints() > 0:
                app = vtk.vtkAppendPolyData()
                app.AddInputData(frag)
                app.AddInputData(cap_pd)
                app.Update()
                cl = vtk.vtkCleanPolyData()
                cl.SetInputConnection(app.GetOutputPort())
                cl.Update()
                return cl.GetOutput()
            return frag

        p1 = cap_fragment(p1)
        p2 = cap_fragment(p2)

        c1=np.array(self.get_center(p1)); c2=np.array(self.get_center(p2))
        if abs(np.dot(c1-msp_o, msp_n)) > abs(np.dot(c2-msp_o, msp_n)): return p1, p2
        return p2, p1

    def keep_largest_island(self, pd):
        c=vtk.vtkPolyDataConnectivityFilter(); c.SetInputData(pd); c.SetExtractionModeToLargestRegion(); c.Update()
        cl=vtk.vtkCleanPolyData(); cl.SetInputConnection(c.GetOutputPort()); cl.Update()
        return cl.GetOutput()

    def get_center(self, pd):
        c=vtk.vtkCenterOfMass(); c.SetInputData(pd); c.Update()
        return c.GetCenter()

    def create_fiducial_node(self, name, pos, color=(1,0,0)):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        n = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsFiducialNode", name)
        n.AddControlPointWorld(vtk.vtkVector3d(pos[0], pos[1], pos[2]))
        n.GetDisplayNode().SetSelectedColor(color)
        
    def create_angle_node(self, name, p1, p2, p3):
        try: slicer.mrmlScene.RemoveNode(slicer.util.getNode(name))
        except: pass
        n = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsAngleNode", name)
        n.AddControlPointWorld(vtk.vtkVector3d(p1)); n.AddControlPointWorld(vtk.vtkVector3d(p2)); n.AddControlPointWorld(vtk.vtkVector3d(p3))
        n.GetDisplayNode().SetColor(1, 1, 0)

    def calculate_angle_deg(self, A, B, C):
        BA = A - B; BC = C - B
        norm1 = np.linalg.norm(BA)
        norm2 = np.linalg.norm(BC)
        if norm1 == 0 or norm2 == 0: return 0.0
        cosine_angle = np.dot(BA, BC) / (norm1 * norm2)
        angle = np.arccos(np.clip(cosine_angle, -1.0, 1.0))
        return np.degrees(angle)

    def solidify(self, polyData, thickness=1.0):
        extruder = vtk.vtkLinearExtrusionFilter()
        extruder.SetInputData(polyData)
        extruder.SetExtrusionTypeToNormalExtrusion()
        extruder.SetScaleFactor(thickness)
        extruder.Update()
        cleaner = vtk.vtkCleanPolyData()
        cleaner.SetInputData(extruder.GetOutput())
        cleaner.Update()
        return cleaner.GetOutput()
    
    def smooth_model(self, polyData, iterations=30, relaxation=0.2):
        smoothFilter = vtk.vtkSmoothPolyDataFilter()
        smoothFilter.SetInputData(polyData)
        smoothFilter.SetNumberOfIterations(iterations)
        smoothFilter.SetRelaxationFactor(relaxation)
        smoothFilter.FeatureEdgeSmoothingOff()
        smoothFilter.BoundarySmoothingOn()
        smoothFilter.Update()
        cleaner = vtk.vtkCleanPolyData()
        cleaner.SetInputData(smoothFilter.GetOutput())
        cleaner.Update()
        return cleaner.GetOutput()

    def rotate_vector(self, vector, axis, angle_degrees):
        theta = math.radians(angle_degrees)
        cos_t = math.cos(theta)
        sin_t = math.sin(theta)
        cross_prod = np.cross(axis, vector)
        return vector * cos_t + cross_prod * sin_t
    
    # --------------------------------------------------------------------------
    # BƯỚC MỞ RỘNG: TẠO SUPPORT IN 3D (PILLAR)
    # --------------------------------------------------------------------------
    def create_ribbon_polydata(self, curve_node, angle, depth, out, ext_f, ext_b):
        if not curve_node: return None
        pts = []
        n = curve_node.GetNumberOfControlPoints()
        if n < 2: return None
        for i in range(n):
            p = [0.0]*3
            curve_node.GetNthControlPointPosition(i, p)
            pts.append(np.array(p))

        if ext_b > 0:
            v = pts[0] - pts[1]
            nm = np.linalg.norm(v)
            if nm > 0: pts.insert(0, pts[0] + (v/nm)*ext_b)
        if ext_f > 0:
            v = pts[-1] - pts[-2]
            nm = np.linalg.norm(v)
            if nm > 0: pts.append(pts[-1] + (v/nm)*ext_f)

        points_vtk = vtk.vtkPoints()
        cells_vtk = vtk.vtkCellArray()
        up_ref = np.array([0.0, 0.0, 1.0])

        for i in range(len(pts)):
            curr_p = pts[i]
            if i < len(pts)-1: tangent = pts[i+1] - curr_p
            else: tangent = curr_p - pts[i-1]
            nt = np.linalg.norm(tangent)
            if nt == 0: continue
            tangent /= nt
            
            base_cut = np.cross(tangent, up_ref)
            nb = np.linalg.norm(base_cut)
            if nb > 0: base_cut /= nb
            else: base_cut = np.array([1.0, 0.0, 0.0])

            final_dir = self.rotate_vector(base_cut, tangent, angle)
            
            vec_to_origin = -curr_p
            if np.dot(final_dir, vec_to_origin) < 0: final_dir = -final_dir

            p_in = curr_p + final_dir * depth
            p_out = curr_p - final_dir * out
            
            idx_in = points_vtk.InsertNextPoint(p_in)
            idx_out = points_vtk.InsertNextPoint(p_out)
            
            if i > 0:
                tri1 = vtk.vtkTriangle()
                tri1.GetPointIds().SetId(0, idx_in - 2)
                tri1.GetPointIds().SetId(1, idx_out - 2)
                tri1.GetPointIds().SetId(2, idx_out)
                cells_vtk.InsertNextCell(tri1)
                
                tri2 = vtk.vtkTriangle()
                tri2.GetPointIds().SetId(0, idx_in - 2)
                tri2.GetPointIds().SetId(1, idx_out)
                tri2.GetPointIds().SetId(2, idx_in)
                cells_vtk.InsertNextCell(tri2)

        poly = vtk.vtkPolyData()
        poly.SetPoints(points_vtk)
        poly.SetPolys(cells_vtk)
        
        normals = vtk.vtkPolyDataNormals()
        normals.SetInputData(poly)
        normals.SetFeatureAngle(60.0)
        normals.Update()
        return normals.GetOutput()

    def create_mirror_curve_node(self, src_node, name):
        if not src_node or self.msp_origin is None or self.msp_normal is None: return None
        dest_node = slicer.mrmlScene.GetFirstNodeByName(name)
        if not dest_node:
            dest_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode", name)
        else:
            dest_node.RemoveAllControlPoints()

        plane_normal = np.array(self.msp_normal, dtype=float)
        plane_normal = plane_normal / np.linalg.norm(plane_normal)
        plane_origin = np.array(self.msp_origin, dtype=float)
        n = src_node.GetNumberOfDefinedControlPoints()

        for i in range(n):
            p_old = [0,0,0]
            src_node.GetNthControlPointPosition(i, p_old)
            p_old = np.array(p_old, dtype=float)
            v = p_old - plane_origin
            dist = np.dot(v, plane_normal)
            p_new = p_old - 2.0 * dist * plane_normal
            dest_node.AddControlPoint(p_new.tolist())
        return dest_node
    
    def init_genio_plane_from_curve(self, lCutNode, meNode=None):
        planeName = "Genio_Cut_Plane"
        
        # 1. Lấy vị trí trung tâm của đường cong L-cut
        n = lCutNode.GetNumberOfControlPoints()
        if n < 2:
            raise ValueError("Đường cắt L cần ít nhất 2 điểm.")
        
        # Tính điểm trung bình của các điểm điều khiển trên Curve
        sum_pos = np.array([0.0, 0.0, 0.0])
        for i in range(n):
            p = [0.0]*3
            lCutNode.GetNthControlPointPositionWorld(i, p)
            sum_pos += np.array(p)
        center = sum_pos / n

        # 2. Xác định hướng (Normal)
        # Ta có thể lấy vector tiếp tuyến tại điểm giữa của curve để làm hướng tham chiếu
        # Hoặc dùng hướng mặc định tối ưu cho trượt cằm
        normal = [0.0, -0.3, 1.0] 
        norm_len = np.linalg.norm(normal)
        normal = [n/norm_len for n in normal]

        # 3. Tạo/Cập nhật Plane
        self.create_markups_plane(planeName, center.tolist(), normal, size=(60, 50))
        
        # Chuyển sang module Markups để người dùng thấy thanh điều khiển
        slicer.util.selectModule("Markups")

    def init_genio_plane_from_dual_curves(self, lCutNode, lMirrorNode):
        """
        Tạo mặt phẳng cắt đi qua trung bình của cả hai đường L và L_mirror.
        """
        if not lCutNode or not lMirrorNode:
            raise ValueError("Cần cả hai đường L và L_mirror để tính toán mặt phẳng đối xứng.")

        # 1. Thu thập tất cả các điểm từ cả hai đường
        all_points = []
        
        # Lấy điểm từ đường L
        for i in range(lCutNode.GetNumberOfControlPoints()):
            p = [0, 0, 0]
            lCutNode.GetNthControlPointPositionWorld(i, p)
            all_points.append(p)
            
        # Lấy điểm từ đường L_mirror
        for i in range(lMirrorNode.GetNumberOfControlPoints()):
            p = [0, 0, 0]
            lMirrorNode.GetNthControlPointPositionWorld(i, p)
            all_points.append(p)

        if len(all_points) < 3:
            raise ValueError("Không đủ điểm để tạo mặt phẳng (cần ít nhất 3 điểm).")

        center, normal = self.fit_plane_svd(all_points)

        # 3. Định hướng lại pháp tuyến (Normal) 
        # Đảm bảo mặt phẳng hướng lên trên (trục Z dương) để dễ quan sát
        if normal[2] < 0:
            normal = -normal

        # 4. Tạo hoặc cập nhật mặt phẳng Genio_Cut_Plane
        planeName = "Genio_Cut_Plane"
        self.create_markups_plane(planeName, center.tolist(), normal.tolist(), size=(80, 60))
        
        print(f"✅ Đã tạo mặt phẳng cắt cân đối qua L và L_mirror.")
        slicer.util.selectModule("Markups")

    def run_step_5_create_fragment_guides(self, clearance, shell):
        sides_config = [
            {
                "side_name": "Bên Trái (L)",
                "bone": "bone_L_pd",
                "curve": "OC_L",
                "extended_curve": "OC_L_Extended",
                "cut_surface": "Mat_Phang_Cat_L",
                "part1": "Mang_L_1",
                "part2": "Mang_L_2"
            },
            {
                "side_name": "Bên Phải (R)",
                "bone": "bone_R_pd",
                "curve": "OC_R",
                "extended_curve": "OC_R_Extended",
                "cut_surface": "Mat_Phang_Cat_R",
                "part1": "Mang_R_1",
                "part2": "Mang_R_2"
            }
        ]
        for config in sides_config:
            print(f"\n--- ĐANG XỬ LÝ: {config['side_name']} ---")
            
            # Bước 1: Kéo dài đường cong tiếp tuyến 50mm
            ext_curve = self.extend_curve_node(
                curve_name=config["curve"], 
                extend_len=50.0, 
                output_curve_name=config["extended_curve"]
            )
            
            # Bước 2: Tạo mặt phẳng cắt từ đường cong đã kéo dài
            if ext_curve:
                surface_pd = self.create_cut_surface(
                    extended_curve_node=ext_curve, 
                    surface_name=config["cut_surface"]
                )
                
                # Bước 3: Tạo máng xương và cắt đôi thành 2 mảnh
                if surface_pd:
                    self.create_and_split_guide(
                        bone_name=config["bone"],
                        surface_pd=surface_pd,
                        clearance=clearance,
                        shell=shell,
                        part1_name=config["part1"],
                        part2_name=config["part2"]
                    )
        

        # self.create_and_split_Lguide('bone_L_pd', 'OC_L', clearance, shell, "Mang_L_1", "Mang_L_2")
        # self.create_and_split_Rguide('bone_R_pd', 'OC_R', clearance, shell, "Mang_R_1", "Mang_R_2")    

        print("✅ Đã hoàn thành tạo máng ôm toàn bộ bone_1 và bone_2.")


    def create_and_split_Rguide(self, bone_name, curve_name, clearance=0.2, shell=2.0, part1_name="Part_1", part2_name="Part_2"):
        # 1. Lấy Node từ Scene
        bone_node = slicer.mrmlScene.GetFirstNodeByName(bone_name)
        curve_node = slicer.mrmlScene.GetFirstNodeByName(curve_name)
        
        if not bone_node or not curve_node:
            print(f"❌ Không tìm thấy node {bone_name} hoặc {curve_name}"); return

        # 2. Tạo PolyData Máng (Implicit Distance)
        bone_pd = bone_node.GetPolyData()
        dist_func = vtk.vtkImplicitPolyDataDistance()
        dist_func.SetInput(bone_pd)
        
        bounds = [0]*6
        bone_pd.GetBounds(bounds)
        pad = shell + clearance + 5.0
        
        sample = vtk.vtkSampleFunction()
        sample.SetImplicitFunction(dist_func)
        sample.SetModelBounds(bounds[0]-pad, bounds[1]+pad, bounds[2]-pad, bounds[3]+pad, bounds[4]-pad, bounds[5]+pad)
        sample.SetSampleDimensions(150, 150, 150)
        
        thresh = vtk.vtkImageThreshold()
        thresh.SetInputConnection(sample.GetOutputPort())
        thresh.ThresholdBetween(clearance, clearance + shell)
        thresh.SetInValue(1); thresh.SetOutValue(0); thresh.SetOutputScalarTypeToUnsignedChar()
        
        mc = vtk.vtkDiscreteMarchingCubes()
        mc.SetInputConnection(thresh.GetOutputPort())
        mc.Update()
        guide_pd = mc.GetOutput()

        # 3. Tạo mặt cắt từ đường cong (Extrusion)
        curve_pd = vtk.vtkPolyData()
        if hasattr(curve_node, 'GetCurvePolyData'): 
            curve_node.GetCurvePolyData(curve_pd)
        else:
            pts = curve_node.GetCurvePointsWorld()
            curve_pd.SetPoints(pts)
            lines = vtk.vtkCellArray(); line = vtk.vtkPolyLine()
            line.GetPointIds().SetNumberOfIds(pts.GetNumberOfPoints())
            for i in range(pts.GetNumberOfPoints()): line.GetPointIds().SetId(i, i)
            lines.InsertNextCell(line); curve_pd.SetLines(lines)

        extrude = vtk.vtkLinearExtrusionFilter()
        extrude.SetInputData(curve_pd)
        extrude.SetVector(0, 0, 500) # Quét theo trục Z
        extrude.Update()
        
        clip_func = vtk.vtkImplicitPolyDataDistance()
        clip_func.SetInput(extrude.GetOutput())

        # 4. Chia tách và hiển thị kết quả
        # Cấu hình: (is_inside, suffix_name, color_rgb)
        configs = [(True, part1_name, [0.1, 0.7, 0.1]), (False, part2_name, [0.7, 0.1, 0.1])]
        
        for is_inside, current_name, color in configs:
            
            clipper = vtk.vtkClipPolyData()
            clipper.SetInputData(guide_pd)
            clipper.SetClipFunction(clip_func)
            clipper.SetInsideOut(is_inside)
            
            smoother = vtk.vtkWindowedSincPolyDataFilter()
            smoother.SetInputConnection(clipper.GetOutputPort())
            smoother.SetNumberOfIterations(50); smoother.BoundarySmoothingOn()
            
            normals = vtk.vtkPolyDataNormals()
            normals.SetInputConnection(smoother.GetOutputPort())
            normals.AutoOrientNormalsOn(); normals.Update()

            old = slicer.mrmlScene.GetFirstNodeByName(current_name)
            if old: slicer.mrmlScene.RemoveNode(old)
            
            node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", current_name)
            node.SetAndObservePolyData(normals.GetOutput())
            node.CreateDefaultDisplayNodes()
            node.GetDisplayNode().SetColor(color)

        bone_node.SetDisplayVisibility(0)
        print(f"✅ Đã xử lý xong bên PHẢI: {part1_name} và {part2_name}")

    def create_and_split_Lguide(self, bone_name, curve_name, clearance=0.2, shell=2.0, part1_name="Part_1", part2_name="Part_2"):
        # 1. Lấy Node từ Scene
        bone_node = slicer.mrmlScene.GetFirstNodeByName(bone_name)
        curve_node = slicer.mrmlScene.GetFirstNodeByName(curve_name)
        
        if not bone_node or not curve_node:
            print(f"❌ Không tìm thấy node {bone_name} hoặc {curve_name}"); return

        # 2. Tạo PolyData Máng (Implicit Distance)
        bone_pd = bone_node.GetPolyData()
        dist_func = vtk.vtkImplicitPolyDataDistance()
        dist_func.SetInput(bone_pd)
        
        bounds = [0]*6
        bone_pd.GetBounds(bounds)
        pad = shell + clearance + 5.0
        
        sample = vtk.vtkSampleFunction()
        sample.SetImplicitFunction(dist_func)
        sample.SetModelBounds(bounds[0]-pad, bounds[1]+pad, bounds[2]-pad, bounds[3]+pad, bounds[4]-pad, bounds[5]+pad)
        sample.SetSampleDimensions(150, 150, 150)
        
        thresh = vtk.vtkImageThreshold()
        thresh.SetInputConnection(sample.GetOutputPort())
        thresh.ThresholdBetween(clearance, clearance + shell)
        thresh.SetInValue(1); thresh.SetOutValue(0); thresh.SetOutputScalarTypeToUnsignedChar()
        
        mc = vtk.vtkDiscreteMarchingCubes()
        mc.SetInputConnection(thresh.GetOutputPort())
        mc.Update()
        guide_pd = mc.GetOutput()

        # 3. Tạo mặt cắt từ đường cong (Extrusion)
        curve_pd = vtk.vtkPolyData()
        if hasattr(curve_node, 'GetCurvePolyData'): curve_node.GetCurvePolyData(curve_pd)
        else:
            pts = curve_node.GetCurvePointsWorld()
            curve_pd.SetPoints(pts)
            lines = vtk.vtkCellArray(); line = vtk.vtkPolyLine()
            line.GetPointIds().SetNumberOfIds(pts.GetNumberOfPoints())
            for i in range(pts.GetNumberOfPoints()): line.GetPointIds().SetId(i, i)
            lines.InsertNextCell(line); curve_pd.SetLines(lines)

        extrude = vtk.vtkLinearExtrusionFilter()
        extrude.SetInputData(curve_pd)
        extrude.SetVector(0, 0, 500)
        extrude.Update()
        
        clip_func = vtk.vtkImplicitPolyDataDistance()
        clip_func.SetInput(extrude.GetOutput())

        # 4. Chia tách và hiển thị
        configs = [(True, part1_name, [0.2, 0.8, 0.2]), (False, part2_name, [0.8, 0.2, 0.2])]
        for is_inside, name, color in configs:
            clipper = vtk.vtkClipPolyData()
            clipper.SetInputData(guide_pd)
            clipper.SetClipFunction(clip_func)
            clipper.SetInsideOut(is_inside)
            
            smoother = vtk.vtkWindowedSincPolyDataFilter()
            smoother.SetInputConnection(clipper.GetOutputPort())
            smoother.SetNumberOfIterations(50); smoother.BoundarySmoothingOn()
            
            normals = vtk.vtkPolyDataNormals()
            normals.SetInputConnection(smoother.GetOutputPort())
            normals.AutoOrientNormalsOn(); normals.Update()

            old = slicer.mrmlScene.GetFirstNodeByName(name)
            if old: slicer.mrmlScene.RemoveNode(old)
            
            node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", name)
            node.SetAndObservePolyData(normals.GetOutput())
            node.CreateDefaultDisplayNodes()
            node.GetDisplayNode().SetColor(color)

        bone_node.SetDisplayVisibility(0)
        print(f"✅ Đã tạo xong {part1_name} và {part2_name}")

    def run_step_4_create_oc_mirror(self, curve_oc=None):
        # 1. LẤY DỮ LIỆU ĐẦU VÀO
        if curve_oc is None:
            # Ưu tiên lấy từ Selector nếu bạn đang làm module GUI, nếu không thì dùng tên mặc định
            curve_oc = getattr(self, "curveSelector", None)
            curve_oc = curve_oc.currentNode() if curve_oc else slicer.util.getNode('OC')
            
        plane_msp = slicer.util.getNode('MSP_Auto')
        
        # Lấy model xương để snap (thay 'Mandible' bằng tên chính xác của bạn)
        try:
            model_bone = slicer.util.getNode('Mandible')
        except:
            model_bone = None
            print("⚠️ Cảnh báo: Không tìm thấy node 'Mandible', đường mirror sẽ không bám được vào xương.")

        if not curve_oc or not plane_msp:
            print("❌ Lỗi: Thiếu node 'OC' hoặc 'MSP_Auto'.")
            return

        print(f"--- Đang thực thi Mirror & Snap cho: {curve_oc.GetName()} ---")

        # --- 2. LẤY THÔNG SỐ MẶT PHẲNG ---
        normal_msp = np.zeros(3)
        origin_msp = np.zeros(3)
        plane_msp.GetNormalWorld(normal_msp)
        plane_msp.GetOriginWorld(origin_msp)
        normal_msp = normal_msp / np.linalg.norm(normal_msp)

        # --- 3. QUẢN LÝ NODE OC_MIRROR ---
        mirror_node_name = "OC_Mirror"
        nodes = slicer.mrmlScene.GetNodesByName(mirror_node_name)
        for n in range(nodes.GetNumberOfItems()):
            slicer.mrmlScene.RemoveNode(nodes.GetItemAsObject(n))
            
        mirror_curve = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode", mirror_node_name)

        # --- 4. THIẾT LẬP BỘ SNAP (Nếu có model xương) ---
        cell_locator = None
        if model_bone:
            cell_locator = vtk.vtkStaticCellLocator()
            cell_locator.SetDataSet(model_bone.GetPolyData())
            cell_locator.BuildLocator()

        # --- 5. TÍNH TOÁN VÀ SNAP ---
        num_points = curve_oc.GetNumberOfControlPoints()
        if num_points == 0:
            print("❌ Lỗi: Curve gốc không có điểm.")
            return

        for i in range(num_points):
            p = np.zeros(3)
            curve_oc.GetNthControlPointPositionWorld(i, p)
            
            # A. Tính đối xứng lý tưởng
            v = p - origin_msp
            dist = np.dot(v, normal_msp)
            p_mirrored = p - 2 * dist * normal_msp
            
            # B. Snap vào xương (nếu có locator)
            final_point = p_mirrored
            if cell_locator:
                closest_p = [0,0,0]
                cell_id = vtk.reference(0); sub_id = vtk.reference(0); dist2 = vtk.reference(0.0)
                cell_locator.FindClosestPoint(p_mirrored, closest_p, cell_id, sub_id, dist2)
                final_point = closest_p
                
            mirror_curve.AddControlPoint(final_point)

        # --- 6. HIỂN THỊ ---
        mirror_curve.CreateDefaultDisplayNodes()
        display_node = mirror_curve.GetDisplayNode()
        if display_node:
            display_node.SetSelectedColor(0, 1, 0) # Màu xanh lá để phân biệt với đường cũ
            display_node.SetGlyphScale(2.5)
            display_node.SetTextScale(2.5)
            display_node.SetVisibility(True)

        print(f"✅ Đã tạo thành công: {mirror_node_name}")
        return mirror_curve

    def extend_curve_node(self, curve_name, extend_len=50.0, output_curve_name="Curve_Extended"):
        """
        Lấy đường cong gốc, nội suy lấy danh sách điểm chuẩn, 
        kéo dài 2 đầu mút và tạo một Markups Curve Node mới ổn định trong Scene.
        """
        curve_node = slicer.mrmlScene.GetFirstNodeByName(curve_name)
        if not curve_node:
            print(f"❌ Không tìm thấy đường cong: {curve_name}")
            return None

        # Lấy các điểm nội suy thực tế dọc theo đường cong (World coordinate)
        curve_pts = curve_node.GetCurvePointsWorld()
        num_pts = curve_pts.GetNumberOfPoints()

        if num_pts < 2:
            print(f"❌ Đường cong {curve_name} không đủ điểm để tính toán tiếp tuyến.")
            return None

        # Tính toán vị trí kéo dài tại 2 đầu mút
        p0 = np.array(curve_pts.GetPoint(0))
        p1 = np.array(curve_pts.GetPoint(1))
        pn = np.array(curve_pts.GetPoint(num_pts - 1))
        pn_1 = np.array(curve_pts.GetPoint(num_pts - 2))

        # Tính toán vector hướng tiếp tuyến (normalized)
        dir_start = (p0 - p1) / np.linalg.norm(p0 - p1)
        dir_end = (pn - pn_1) / np.linalg.norm(pn - pn_1)

        # Điểm mới sau khi kéo dài
        extended_start = p0 + dir_start * extend_len
        extended_end = pn + dir_end * extend_len

        # Tạo hoặc reset Node Markups Curve mới trong Slicer
        extended_node = slicer.mrmlScene.GetFirstNodeByName(output_curve_name)
        if extended_node:
            slicer.mrmlScene.RemoveNode(extended_node)

        extended_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLMarkupsCurveNode", output_curve_name)
        extended_node.CreateDefaultDisplayNodes()
        extended_node.SetLocked(True)

        # Đưa danh sách điểm (gồm 2 điểm kéo dài mới) vào Node mới
        extended_node.AddControlPoint(extended_start)
        
        num_control_pts = curve_node.GetNumberOfControlPoints()
        for i in range(num_control_pts):
            pos = [0, 0, 0]
            curve_node.GetNthControlPointPositionWorld(i, pos)
            extended_node.AddControlPoint(pos)

        extended_node.AddControlPoint(extended_end)

        # Định dạng hiển thị đường kéo dài (Màu vàng)
        extended_node.GetDisplayNode().SetSelectedColor(1, 1, 0)
        extended_node.GetDisplayNode().SetGlyphScale(1.0) 
        
        print(f"✔️ Đã tạo thành công đường cong kéo dài: {output_curve_name}")
        return extended_node

    def create_cut_surface(self,extended_curve_node, surface_name="CutSurface", extrude_height=100.0):
        """
        Dựng mặt phẳng cắt từ đường cong đã được kéo dài bằng cách quét (extrude) dọc theo trục Z.
        """
        if not extended_curve_node:
            return None

        pts = extended_curve_node.GetCurvePointsWorld()
        
        curve_pd = vtk.vtkPolyData()
        curve_pd.SetPoints(pts)

        lines = vtk.vtkCellArray()
        polyline = vtk.vtkPolyLine()
        polyline.GetPointIds().SetNumberOfIds(pts.GetNumberOfPoints())
        for i in range(pts.GetNumberOfPoints()):
            polyline.GetPointIds().SetId(i, i)
        lines.InsertNextCell(polyline)
        curve_pd.SetLines(lines)

        # Tạo dịch chuyển Z lên và xuống (Extrusion) dựa theo chiều cao thiết lập
        tf_up = vtk.vtkTransform()
        tf_up.Translate(0, 0, extrude_height)

        tf_down = vtk.vtkTransform()
        tf_down.Translate(0, 0, -extrude_height)

        up_f = vtk.vtkTransformPolyDataFilter()
        up_f.SetInputData(curve_pd)
        up_f.SetTransform(tf_up)
        up_f.Update()

        down_f = vtk.vtkTransformPolyDataFilter()
        down_f.SetInputData(curve_pd)
        down_f.SetTransform(tf_down)
        down_f.Update()

        up_pd = up_f.GetOutput()
        down_pd = down_f.GetOutput()

        # Đồng bộ hướng chạy của 2 biên để tránh xoắn bề mặt
        def ensure_same_direction(pd1, pd2):
            p1_start = np.array(pd1.GetPoint(0))
            p2_start = np.array(pd2.GetPoint(0))
            p2_end = np.array(pd2.GetPoint(pd2.GetNumberOfPoints() - 1))

            if np.linalg.norm(p1_start - p2_start) > np.linalg.norm(p1_start - p2_end):
                reverse = vtk.vtkReverseSense()
                reverse.SetInputData(pd2)
                reverse.ReverseCellsOn()
                reverse.Update()
                return reverse.GetOutput()
            return pd2

        down_pd = ensure_same_direction(up_pd, down_pd)

        # Ghép dữ liệu và dựng mặt ruled
        append = vtk.vtkAppendPolyData()
        append.AddInputData(up_pd)
        append.AddInputData(down_pd)
        append.Update()

        strip = vtk.vtkStripper()
        strip.SetInputConnection(append.GetOutputPort())
        strip.Update()

        ruled = vtk.vtkRuledSurfaceFilter()
        ruled.SetInputConnection(strip.GetOutputPort())
        ruled.SetRuledModeToResample()
        ruled.SetResolution(200, 50)
        ruled.Update()

        surface_pd = ruled.GetOutput()

        # Tạo hoặc cập nhật hiển thị trên Slicer scene
        old_surface = slicer.mrmlScene.GetFirstNodeByName(surface_name)
        if old_surface:
            slicer.mrmlScene.RemoveNode(old_surface)

        surface_node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", surface_name)
        surface_node.SetAndObservePolyData(surface_pd)
        surface_node.CreateDefaultDisplayNodes()

        display = surface_node.GetDisplayNode()
        display.SetColor(0.2, 0.6, 1.0) 
        display.SetOpacity(0.4)         

        print(f"✔️ Đã tạo xong mặt phẳng cắt: {surface_name}")
        return surface_pd

    def create_and_split_guide(self,bone_name,surface_pd, clearance=0.2, shell=2.0, part1_name="Part_1",part2_name="Part_2"):
        """
        Tạo máng ôm xương (Offset) và dùng mặt cắt (surface_pd) để chia đôi máng.
        """
        bone_node = slicer.mrmlScene.GetFirstNodeByName(bone_name)
        if not bone_node:
            print(f"❌ Thiếu node xương: {bone_name}!")
            return

        bone_pd = bone_node.GetPolyData()

        # 1. Tạo máng thô (Offset)
        dist = vtk.vtkImplicitPolyDataDistance()
        dist.SetInput(bone_pd)

        bounds = [0] * 6
        bone_pd.GetBounds(bounds)
        pad = shell + clearance + 10.0  

        sample = vtk.vtkSampleFunction()
        sample.SetImplicitFunction(dist)
        sample.SetModelBounds(
            bounds[0] - pad, bounds[1] + pad,
            bounds[2] - pad, bounds[3] + pad,
            bounds[4] - pad, bounds[5] + pad
        )
        sample.SetSampleDimensions(150, 150, 150)

        thresh = vtk.vtkImageThreshold()
        thresh.SetInputConnection(sample.GetOutputPort())
        thresh.ThresholdBetween(clearance, clearance + shell)
        thresh.SetInValue(1)
        thresh.SetOutValue(0)
        thresh.SetOutputScalarTypeToUnsignedChar()

        mc = vtk.vtkDiscreteMarchingCubes()
        mc.SetInputConnection(thresh.GetOutputPort())
        mc.Update()

        # Đồng nhất lại Vector pháp tuyến cho máng tránh lỗi bề mặt
        guide_normals = vtk.vtkPolyDataNormals()
        guide_normals.SetInputConnection(mc.GetOutputPort())
        guide_normals.AutoOrientNormalsOn()
        guide_normals.ConsistencyOn()
        guide_normals.Update()
        guide_pd_clean = guide_normals.GetOutput()

        # 2. Đồng nhất pháp tuyến mặt phẳng cắt để phép tính khoảng cách chuẩn xác
        surface_normals = vtk.vtkPolyDataNormals()
        surface_normals.SetInputData(surface_pd)
        surface_normals.AutoOrientNormalsOn()
        surface_normals.ConsistencyOn()
        surface_normals.Update()
        surface_pd_clean = surface_normals.GetOutput()

        clip_func = vtk.vtkImplicitPolyDataDistance()
        clip_func.SetInput(surface_pd_clean)

        # 3. Tiến hành cắt đôi máng hướng dẫn
        configs = [
            (True, part1_name, [0, 1, 0]),  # Phần 1: Màu xanh lá
            (False, part2_name, [1, 0, 0])  # Phần 2: Màu đỏ
        ]

        for inside, name, color in configs:
            clipper = vtk.vtkClipPolyData()
            clipper.SetInputData(guide_pd_clean)
            clipper.SetClipFunction(clip_func)
            clipper.SetInsideOut(inside)
            clipper.Update()

            # Kiểm tra điều kiện lỗi rỗng
            if clipper.GetOutput().GetNumberOfPoints() == 0:
                print(f"⚠️ Cảnh báo: Phần cắt '{name}' bị rỗng. Vui lòng kiểm tra lại phạm vi bao phủ của mặt cắt!")

            # Làm mịn vết cắt đẹp hơn
            smooth = vtk.vtkWindowedSincPolyDataFilter()
            smooth.SetInputConnection(clipper.GetOutputPort())
            smooth.SetNumberOfIterations(20)
            smooth.BoundarySmoothingOn()  

            final_normals = vtk.vtkPolyDataNormals()
            final_normals.SetInputConnection(smooth.GetOutputPort())
            final_normals.AutoOrientNormalsOn()
            final_normals.ConsistencyOn()
            final_normals.Update()

            # Cập nhật hiển thị lên Slicer scene
            old = slicer.mrmlScene.GetFirstNodeByName(name)
            if old:
                slicer.mrmlScene.RemoveNode(old)

            node = slicer.mrmlScene.AddNewNodeByClass("vtkMRMLModelNode", name)
            node.SetAndObservePolyData(final_normals.GetOutput())
            node.CreateDefaultDisplayNodes()
            node.GetDisplayNode().SetColor(color)

        bone_node.SetDisplayVisibility(0)
        print(f"🎯 DONE: Đã tạo và  thành công máng cho {bone_name}!")