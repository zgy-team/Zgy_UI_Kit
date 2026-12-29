import os,sys,time,statistics
os.environ['QT_QPA_PLATFORM']='offscreen'
from zgy_ui.qt import QtWidgets as w,QtCore as c
from zgy_ui.widgets import scroll_page,GlassCard,MotionButton
from zgy_ui.liquid import LiquidComboBox,available
from zgy_ui.theme import apply_theme
app=w.QApplication([])
root=w.QWidget();root.resize(650,660)
layout=w.QVBoxLayout(root);scroll,rows=scroll_page();layout.addWidget(scroll)
cards=[];buttons=[];combos=[]
for i in range(24):
    card=GlassCard('Export settings %d'%i); card.setMinimumHeight(144)
    bar=w.QHBoxLayout();card.content.addLayout(bar)
    for j in range(3):
        btn=MotionButton('Choose %d'%j);bar.addWidget(btn);buttons.append(btn)
    combo=LiquidComboBox();combo.addItems(['one','two','three']);card.content.addWidget(combo);combos.append(combo)
    rows.addWidget(card);cards.append(card)
apply_theme(root,'liquid-dark');root.show()
def wait(ms):
    loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit);loop.exec_() if hasattr(loop,'exec_') else loop.exec()
wait(300);root.grab()
def count():
    return sum(a.material_builds for a in cards)+sum(a._optics.build_count for a in buttons)+sum(a._lens.build_count for a in combos)
b=count(); times=[]
for i in range(1,41):
    t=time.perf_counter();scroll.verticalScrollBar().setValue(i*15);app.processEvents();root.grab()
    times.append((time.perf_counter()-t)*1000)
m=count()-b
wait(180);root.grab()
print('QT',w.__name__,'numpy',available(),'steps',len(times),'scroll builds',m,'settle builds',count()-b-m,'median',round(statistics.median(times),2),'p95',round(sorted(times)[37],2))
root.close()

