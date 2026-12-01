"""Offline, searchable HTML user guide for MagmaViscoLab."""
from pathlib import Path
from html import escape
import re
from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QIcon, QImage, QTextDocument, QDesktopServices
from PySide6.QtWidgets import (QDialog, QWidget, QVBoxLayout, QHBoxLayout,
    QSplitter, QTreeWidget, QTreeWidgetItem, QTextBrowser, QLineEdit,
    QLabel, QPushButton, QApplication)
from core.version import APP_DISPLAY_NAME, APP_VERSION

RESOURCES = Path(__file__).resolve().parents[2] / 'resources'
GUIDE = RESOURCES / 'user_guide'
CHAPTERS = (
    ('01_introduction.html', 'Introduction'),
    ('02_getting_started.html', 'Getting started'),
    ('03_input_data.html', 'Input data'),
    ('04_viscosity_models.html', 'Viscosity models'),
    ('05_calibration_policy.html', 'Calibration policy'),
    ('06_calculations.html', 'Calculations'),
    ('07_visualization.html', 'Visualization'),
    ('08_exporting_data.html', 'Exporting data'),
    ('09_notation_units.html', 'Notation and units'),
    ('10_references.html', 'References'),
)

class GuideBrowser(QTextBrowser):
    """Load local guide images directly, independent of the working directory."""

    def loadResource(self, resource_type, url):
        image_type = QTextDocument.ResourceType.ImageResource
        if resource_type in (image_type, image_type.value):
            if url.isLocalFile():
                path = Path(url.toLocalFile())
            elif url.isRelative():
                path = GUIDE / url.path()
            else:
                path = None
            if path is not None:
                image = QImage(str(path))
                if not image.isNull():
                    # Formula PNGs are already anti-aliased at their exact
                    # logical display size. On HiDPI screens, use the master
                    # and smooth-scale to the actual physical pixel size.
                    if path.name.startswith("eq_") and path.suffix.lower() == ".png":
                        ratio = max(1.0, float(self.devicePixelRatioF()))
                        if ratio > 1.0:
                            master = QImage(str(path.parent / "highres" / path.name))
                            if not master.isNull():
                                width = max(1, round(image.width() * ratio))
                                height = max(1, round(image.height() * ratio))
                                image = master.scaled(
                                    width, height,
                                    Qt.AspectRatioMode.IgnoreAspectRatio,
                                    Qt.TransformationMode.SmoothTransformation,
                                )
                                image.setDevicePixelRatio(ratio)
                    return image
        return super().loadResource(resource_type, url)


def resolve_guide_images(source):
    """Use absolute local file URLs for relative image sources in HTML."""
    def absolute(match):
        url = QUrl.fromLocalFile(str(GUIDE / match.group(1)))
        return 'src="' + escape(url.toString(QUrl.ComponentFormattingOption.FullyEncoded), quote=True) + '"'
    return re.sub(r'src="(images/[^"<>]+)"', absolute, source)


class UserGuideWindow(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle(f'{APP_DISPLAY_NAME} — User guide')
        self.setWindowIcon(QIcon(str(RESOURCES / 'logo.png')))
        self.setWindowFlags(Qt.Window | Qt.WindowCloseButtonHint | Qt.WindowMaximizeButtonHint)
        screen = parent.screen() if parent is not None else QApplication.primaryScreen()
        if screen is not None:
            available = screen.availableGeometry()
            width = min(1400, max(480, available.width() - 32))
            height = min(850, max(360, available.height() - 48))
        else:
            width, height = 1400, 850
        self.setMinimumSize(min(720, width), min(480, height))
        self.resize(width, height)
        root = QVBoxLayout(self)
        root.setContentsMargins(0, 0, 0, 0)
        splitter = QSplitter(Qt.Horizontal)
        root.addWidget(splitter)
        navigation = QWidget()
        navigation.setObjectName('guideNavigation')
        nav = QVBoxLayout(navigation)
        nav.setContentsMargins(14, 18, 14, 14)
        heading = QLabel(f'MagmaViscoLab\nUSER GUIDE · {APP_VERSION}')
        heading.setStyleSheet('color:white;font-weight:bold;font-size:12pt;')
        nav.addWidget(heading)
        self.search = QLineEdit()
        self.search.setPlaceholderText('Search contents...')
        self.search.setClearButtonEnabled(True)
        nav.addWidget(self.search)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(0)
        nav.addWidget(self.tree, 1)
        splitter.addWidget(navigation)
        pane = QWidget()
        content = QVBoxLayout(pane)
        content.setContentsMargins(16, 12, 16, 12)
        self.location = QLabel()
        content.addWidget(self.location)
        self.browser = GuideBrowser()
        self.browser.setSearchPaths([str(GUIDE)])
        self.browser.setHorizontalScrollBarPolicy(Qt.ScrollBarAsNeeded)
        self.browser.setOpenLinks(False)
        self.browser.document().setDocumentMargin(18)
        content.addWidget(self.browser, 1)
        bar = QHBoxLayout()
        self.previous = QPushButton('‹ Previous')
        self.next = QPushButton('Next ›')
        self.find_next = QPushButton('Find next')
        bar.addWidget(self.previous)
        bar.addWidget(self.find_next)
        bar.addStretch()
        bar.addWidget(self.next)
        content.addLayout(bar)
        splitter.addWidget(pane)
        splitter.setSizes([220, max(300, width - 220)])
        splitter.setCollapsible(0, False)
        splitter.setStretchFactor(1, 1)
        self.setStyleSheet('''
            QDialog {background:#f4f7f9;}
            #guideNavigation {background:#073c56;}
            QTreeWidget {background:#073c56;color:#e3eef2;border:none;font-size:10pt;}
            QLabel {color:#4f6774;}
            QTreeWidget::item {padding:6px 2px;}
            QTreeWidget::item:selected {background:#19556f;color:white;}
            QTreeWidget::item:hover {background:#19556f;}
            QLineEdit {background:white;color:#18384a;padding:7px;border-radius:5px;}
            QTextBrowser {background:white;color:#30434d;border:1px solid #d2dde3;border-radius:5px;}
            QPushButton {background:white;color:#075f79;border:1px solid #c5d0d6;padding:7px 15px;border-radius:5px;}
            QPushButton:hover {background:#eaf3f7;}
            QPushButton:disabled {color:#a0aeb5;}
        ''')
        self.items = []
        self.pages = []
        self.index = 0
        for i, (filename, title) in enumerate(CHAPTERS):
            path = GUIDE / filename
            try:
                source = path.read_text(encoding='utf-8')
            except OSError:
                source = f'<h1>{escape(title)}</h1><p>Chapter file not found: {escape(filename)}</p>'
            document = QTextDocument()
            document.setHtml(source)
            self.pages.append((source, document.toPlainText().casefold()))
            top = QTreeWidgetItem(self.tree, [f'{i+1}. {title}'])
            top.setData(0, Qt.UserRole, (i, ''))
            self.items.append(top)
        self.tree.currentItemChanged.connect(self.select_item)
        self.search.textChanged.connect(self.filter_contents)
        self.search.returnPressed.connect(self.find_in_page)
        self.find_next.clicked.connect(self.find_in_page)
        self.previous.clicked.connect(lambda: self.go(-1))
        self.next.clicked.connect(lambda: self.go(1))
        self.browser.anchorClicked.connect(self.follow_anchor)
        self.tree.setCurrentItem(self.items[0])

    def select_item(self, item, previous=None):
        if item is None:
            return
        index, anchor = item.data(0, Qt.UserRole)
        self.index = index
        css_path = GUIDE / 'style.css'
        css = css_path.read_text(encoding='utf-8') if css_path.is_file() else ''
        self.browser.document().setDefaultStyleSheet(css)
        self.browser.document().setBaseUrl(QUrl.fromLocalFile(str(GUIDE) + '/'))
        self.browser.setHtml(resolve_guide_images(self.pages[index][0]))
        self.browser.horizontalScrollBar().setValue(0)
        self.browser.scrollToAnchor(anchor) if anchor else self.browser.verticalScrollBar().setValue(0)
        self.location.setText(f'USER GUIDE / CHAPTER {index+1} / {CHAPTERS[index][1]}')
        self.previous.setEnabled(index > 0)
        self.next.setEnabled(index < len(CHAPTERS)-1)
        self.find_next.setEnabled(bool(self.search.text().strip()))
        item.setExpanded(True)

    def go(self, step):
        index = self.index + step
        if 0 <= index < len(self.items):
            self.search.clear()
            self.tree.setCurrentItem(self.items[index])

    def filter_contents(self, value):
        query = value.strip().casefold()
        visible = []
        for i, item in enumerate(self.items):
            match = not query or query in self.pages[i][1] or query in item.text(0).casefold()
            item.setHidden(not match)
            if match:
                visible.append(i)
        self.find_next.setEnabled(bool(query and visible))
        if query and visible and self.index not in visible:
            self.tree.setCurrentItem(self.items[visible[0]])
        if query and visible:
            self.find_in_page()
        elif query:
            self.location.setText('No matching chapters')
        else:
            self.location.setText(f'USER GUIDE / CHAPTER {self.index+1} / {CHAPTERS[self.index][1]}')

    def find_in_page(self):
        query = self.search.text().strip()
        if not query:
            return
        if not self.browser.find(query):
            cursor = self.browser.textCursor()
            cursor.movePosition(cursor.MoveOperation.Start)
            self.browser.setTextCursor(cursor)
            self.browser.find(query)

    def follow_anchor(self, url):
        if url.scheme() in ("https", "http"):
            QDesktopServices.openUrl(url)
            return
        # Only local anchors and known guide chapters are navigable.
        filename = Path(url.path()).name
        if not filename:
            self.browser.scrollToAnchor(url.fragment())
        else:
            for i, (name, _) in enumerate(CHAPTERS):
                if name == filename:
                    self.tree.setCurrentItem(self.items[i])
                    if url.fragment():
                        self.browser.scrollToAnchor(url.fragment())
                    break
