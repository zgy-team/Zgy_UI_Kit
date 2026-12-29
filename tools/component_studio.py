# coding: utf-8
import os,sys
from pathlib import Path
from importlib import import_module
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from zgy_ui.qt import QtWidgets as w,QtGui as g,QtCore as c
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import GlassCard,MotionButton,GlassCheckBox,role
from zgy_ui.liquid import LiquidButton,LiquidSwitch,LiquidSegments,LiquidComboBox
from zgy_ui.components import AnimatedSwitch
from zgy_ui.motion import set_motion_scale
app=w.QApplication([])
QTest=import_module(w.__name__.split(".")[0]+".QtTest").QTest
out=Path(sys.argv[1]);out.mkdir(parents=True,exist_ok=True)
font_id=g.QFontDatabase.addApplicationFont("C:/Windows/Fonts/msyh.ttc")
if font_id>=0:app.setFont(g.QFont(g.QFontDatabase.applicationFontFamilies(font_id)[0],10))
def wait(ms=240):
 loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit);(getattr(loop,"exec",None) or loop.exec_)();app.processEvents()
root=w.QWidget();root.resize(760,540)
layout=w.QVBoxLayout(root);layout.setContentsMargins(24,20,24,20);layout.setSpacing(14)
title=w.QLabel("ZGY UI KIT  /  COMPONENT STUDIO");title.setProperty("dqRole","title");layout.addWidget(title)
card=GlassCard("Interaction materials");layout.addWidget(card)
row=w.QHBoxLayout();card.content.addLayout(row)
for text,r in (("Primary","primary"),("Secondary",None),("Ghost","ghost"),("Disabled",None)):
 b=MotionButton(text)
 if r:role(b,r)
 if text=="Disabled":b.setEnabled(False)
 row.addWidget(b)
row=w.QHBoxLayout();card.content.addLayout(row)
a=LiquidButton("Clear action");row.addWidget(a)
combo=LiquidComboBox();combo.addItems(["Render scene","Export mesh","Animation"]);row.addWidget(combo)
disabled=LiquidComboBox();disabled.addItem("Unavailable");disabled.setEnabled(False);row.addWidget(disabled)
line=w.QLineEdit("D:/project/cache/shot_001.abc");card.content.addWidget(line)
card2=GlassCard("Selection controls");layout.addWidget(card2)
row=w.QHBoxLayout();card2.content.addLayout(row)
switches=[]
for name,on,enabled in (("Off",False,True),("On",True,True),("Disabled off",False,False),("Disabled on",True,False)):
 s=LiquidSwitch(name);s.setChecked(on);s.setEnabled(enabled);s.setMinimumWidth(140);row.addWidget(s);switches.append(s)
row=w.QHBoxLayout();card2.content.addLayout(row)
for name,on in (("Keep config",True),("Exact meshes",False)):
 chk=GlassCheckBox(name);chk.setChecked(on);row.addWidget(chk)
segment=LiquidSegments(["Overview","ABC","Hair","CSV"]);card2.content.addWidget(segment)
layout.addStretch()
root.show();wait()
for theme in ("liquid-dark","daiqing-dark","heritage"):
 apply_theme(root,theme);wait();root.grab().save(os.path.join(sys.argv[1],theme+".png"))
# Capture the same real native interaction state at fixed intervals.
apply_theme(root,"liquid-dark");root.setFocus();wait()
b=segment._buttons[0];point=b.rect().center()
def shot(name):
    root.grab().save(str(out/(name+".png")))
shot("rest")
APP=app
APP.sendEvent(b,g.QEnterEvent(c.QPointF(point),c.QPointF(point),c.QPointF(b.mapToGlobal(point))))
APP.sendEvent(b,g.QMouseEvent(c.QEvent.MouseMove,c.QPointF(point),c.QPointF(b.mapToGlobal(point)),c.Qt.NoButton,c.Qt.NoButton,c.Qt.NoModifier))
wait(165);shot("hover")
QTest.mousePress(b,c.Qt.LeftButton,c.Qt.NoModifier,point);wait(105);shot("press")
QTest.mouseRelease(b,c.Qt.LeftButton,c.Qt.NoModifier,point);wait(90);shot("release")
wait(250);shot("settled")
root.close()

