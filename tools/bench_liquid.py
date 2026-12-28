"""Event-loop and lens cache benchmark for the real optical component demo."""
import os
os.environ.setdefault("QT_QPA_PLATFORM","offscreen")
import statistics,time
from zgy_ui.qt import QtCore as c,QtWidgets as w
from zgy_ui.liquid import LiquidSegments,LiquidSwitch,LiquidButton,available
from zgy_ui.motion import MotionValue
from liquid_demo import build_liquid_demo

app=w.QApplication.instance() or w.QApplication([])
started=time.perf_counter()
root=build_liquid_demo();root.show();app.processEvents();root.grab()
print("initial_render_ms={:.1f}, numpy={}".format((time.perf_counter()-started)*1000,available()))
segments=root.findChildren(LiquidSegments)
switch=next(s for s in root.findChildren(LiquidSwitch) if s.text()=="后台执行")
btn=next(b for b in root.findChildren(LiquidButton) if b.text()=="开始导出")
nav=segments[1]
loop=c.QEventLoop();last=[time.perf_counter()];intervals=[];count=[0]
def tick():
    now=time.perf_counter();intervals.append((now-last[0])*1000);last[0]=now
def interact():
    i=count[0];count[0]+=1
    nav.setCurrentIndex(i%3);switch.setChecked(bool(i%2));btn.click()
timer=c.QTimer();timer.setTimerType(c.Qt.PreciseTimer);timer.setInterval(16);timer.timeout.connect(tick)
work=c.QTimer();work.setInterval(190);work.timeout.connect(interact)
timer.start();work.start();c.QTimer.singleShot(2400,loop.quit)
(getattr(loop,"exec",None) or loop.exec_)()
timer.stop();work.stop();c.QTimer.singleShot(320,loop.quit);(getattr(loop,"exec",None) or loop.exec_)()
vals=sorted(intervals[1:]);active=sum(m.running for m in root.findChildren(MotionValue))
print("ticks={} retarget={} median_ms={:.2f} p95_ms={:.2f} max_ms={:.2f} above_25ms={} idle_running={}".format(
    len(vals),count[0],statistics.median(vals),vals[int(.95*(len(vals)-1))],max(vals),
    sum(n>25 for n in vals),active))
print("backdrop_builds={} track_builds={} thumb_left={} thumb_right={} button_builds={} selection_builds={}".format(
    root._zgy_material_backdrop.build_count,nav._track.build_count,switch._left.build_count,
    switch._right.build_count,btn._lens.build_count,sum(cache.build_count for cache in nav._endpoint_caches)))
assert active==0
