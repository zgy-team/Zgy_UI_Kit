"""Short Qt event-loop responsiveness benchmark, not a real-host frame-rate claim."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import statistics
import time
import sys
NORMAL='--normal' in sys.argv
from zgy_ui.qt import QtWidgets as w,QtCore as c
from zgy_ui.theme import apply_theme
from zgy_ui.motion import MotionValue
from zgy_ui.components import AnimatedSwitch,AnimatedProgressBar
from zgy_ui.widgets import SidebarPages

app=w.QApplication.instance() or w.QApplication([])
root=w.QWidget();root.resize(780,650);layout=w.QVBoxLayout(root)
nav=SidebarPages()
for k in range(6):nav.addTab(w.QLabel("页面 "+str(k)),str(k))
layout.addWidget(nav,1)
grid=w.QGridLayout();buttons=[];bars=[]
for i in range(16):
    sw=AnimatedSwitch("开关 "+str(i));grid.addWidget(sw,i//4,i%4);buttons.append(sw)
for i in range(4):
    p=AnimatedProgressBar();p.setRange(0,100);grid.addWidget(p,4,i);bars.append(p)
layout.addLayout(grid);apply_theme(root,0);root.show();app.processEvents()
loop=c.QEventLoop();samples=[];last=[time.perf_counter()];retarget=[0]
def tick():
    now=time.perf_counter();samples.append((now-last[0])*1000);last[0]=now
def update():
    i=retarget[0];retarget[0]+=1
    if NORMAL:
        sw=buttons[i%len(buttons)];sw.setChecked(not sw.isChecked())
        bars[i%len(bars)].setValue((i*17)%100)
        if i%3==0:nav.setCurrentIndex((i//3)%nav.count())
    else:
        for j,sw in enumerate(buttons):sw.setChecked(bool((i+j)%2))
        for j,p in enumerate(bars):p.setValue((i*7+j*8)%100)
        nav.setCurrentIndex(i%nav.count())
timer=c.QTimer();timer.setTimerType(c.Qt.PreciseTimer);timer.setInterval(16);timer.timeout.connect(tick)
work=c.QTimer();work.setInterval(180 if NORMAL else 65);work.timeout.connect(update)
timer.start();work.start();c.QTimer.singleShot(2200,loop.quit)
(getattr(loop,"exec",None) or loop.exec_)()
timer.stop();work.stop();c.QTimer.singleShot(300,loop.quit);(getattr(loop,"exec",None) or loop.exec_)()
sorted_ms=sorted(samples[1:]);p95=sorted_ms[int(.95*(len(sorted_ms)-1))]
running=sum(v.running for v in root.findChildren(MotionValue))
print("ticks={} retargets={} median_ms={:.2f} p95_ms={:.2f} max_ms={:.2f} above_25ms={} idle_running={}".format(
    len(sorted_ms),retarget[0],statistics.median(sorted_ms),p95,max(sorted_ms),sum(t>25 for t in sorted_ms),running))
print("mode={} backdrop_builds={} rail_material_builds={}".format(
    "normal" if NORMAL else "stress",root._zgy_material_backdrop.build_count,nav.rail.material_builds))
assert running==0
