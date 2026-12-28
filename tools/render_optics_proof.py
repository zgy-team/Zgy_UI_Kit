"""Render equal backgrounds with/without spatial displacement. No external art."""
from pathlib import Path
from zgy_ui.qt import QtCore as c, QtGui as g, QtWidgets as w
from zgy_ui.theme import apply_theme
from zgy_ui.liquid import render_lens,set_liquid_backdrop
from zgy_ui.material import backdrop_for
from liquid_demo import artwork


def build_proof(output):
    root=w.QWidget();root.resize(840,350)
    apply_theme(root,"liquid-dark")
    # Exactly repeated halves of the same image.
    half=artwork(420,350,False)
    source=g.QImage(840,350,g.QImage.Format_RGBA8888)
    source.fill(c.Qt.transparent)
    p=g.QPainter(source);p.drawImage(0,0,half);p.drawImage(420,0,half);p.end()
    set_liquid_backdrop(root,source);root.show();w.QApplication.processEvents()
    backdrop=backdrop_for(root);backdrop.ensure()
    output_img=source.copy()
    painter=g.QPainter(output_img);painter.setRenderHint(g.QPainter.Antialiasing,True)
    painter.setRenderHint(g.QPainter.SmoothPixmapTransform,True)
    for x,strength,title in ((30,0.,"透明材质 / 无折射"),(450,21.,"光学材质 / 有折射")):
        rect=c.QRectF(x,95,360,145)
        lens=render_lens(backdrop,rect,45,readable=False,strength=strength)
        assert lens is not None
        painter.drawPixmap(rect,lens,c.QRectF(lens.rect()))
        font=g.QFont();font.setPixelSize(20);font.setBold(True);painter.setFont(font)
        painter.setPen(g.QColor("#FFFFFF"));painter.drawText(c.QRectF(x,27,360,40),c.Qt.AlignCenter,title)
        font.setPixelSize(13);font.setBold(False);painter.setFont(font)
        painter.drawText(c.QRectF(x,260,360,32),c.Qt.AlignCenter,"同一背景、同一透镜、高光参数一致")
    painter.end();assert output_img.save(str(output));root.close()
if __name__=="__main__":
    app=w.QApplication.instance() or w.QApplication([])
    build_proof(Path("/tmp/zgy-liquid-proof.png"))
