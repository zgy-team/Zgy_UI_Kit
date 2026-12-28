"""Navigation timing with real Qt event loop; not Maya viewport FPS."""
import os,sys,time,statistics
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
from zgy_ui.qt import QtCore as c,QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.widgets import SidebarPages
from zgy_ui.motion import MotionValue
app=w.QApplication.instance() or w.QApplication([])
width=int(sys.argv[1]) if len(sys.argv)>1 else 330
root=w.QWidget();root.resize(width,812);layout=w.QVBoxLayout(root);layout.setContentsMargins(12,8,12,8)
nav=SidebarPages();layout.addWidget(nav,1)
for name,icon in zip(["Overview","ABC","Hair","CSV","Ref","Queue","Result"],["overview","mesh","hair","csv","reference","queue","result"]):nav.addTab(w.QLabel(name),name,icon)
apply_theme(root,"liquid-dark");root.show();app.processEvents()
def spin(ms):
 loop=c.QEventLoop();c.QTimer.singleShot(ms,loop.quit);(getattr(loop,"exec",None) or loop.exec_)()
spin(180);root.grab()
cached=sum(x.build_count for x in nav.nav_host._caches)
last=[time.perf_counter()];intervals=[];count=[0]
def tick():
 now=time.perf_counter();intervals.append((now-last[0])*1000);last[0]=now
def change():
 count[0]+=1;nav.setCurrentIndex((count[0]*3)%nav.count())
timer=c.QTimer();timer.setTimerType(c.Qt.PreciseTimer);timer.setInterval(16);timer.timeout.connect(tick)
work=c.QTimer();work.setInterval(150);work.timeout.connect(change)
timer.start();work.start();spin(2400);timer.stop();work.stop();spin(340)
vals=sorted(intervals[1:]);after=sum(x.build_count for x in nav.nav_host._caches)
active=sum(x.running for x in root.findChildren(MotionValue))
print("width={} ticks={} nav={} p95={:.2f} max={:.2f} over25={} idle={} lens_before={} lens_after={}".format(width,len(vals),count[0],vals[int(.95*(len(vals)-1))],max(vals),sum(x>25 for x in vals),active,cached,after))
assert active==0 and cached==after
