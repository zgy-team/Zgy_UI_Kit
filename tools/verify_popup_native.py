"""Windows-only Qt popup region proof; standalone hidden test, no desktop capture."""
import ctypes
from ctypes import wintypes
import os
import sys

os.environ.setdefault("QT_QPA_PLATFORM", "windows")
from zgy_ui.qt import QtWidgets as w, QtCore as c
from zgy_ui.liquid import LiquidComboBox
from zgy_ui.theme import apply_theme


def main():
    if sys.platform != "win32":
        print("SKIP: Windows native HWND check")
        return
    app=w.QApplication.instance() or w.QApplication([])
    if app.platformName()!="windows":
        raise RuntimeError("run with QT_QPA_PLATFORM=windows")
    user=ctypes.windll.user32;gdi=ctypes.windll.gdi32
    user.IsWindowVisible.argtypes=[wintypes.HWND];user.IsWindowVisible.restype=wintypes.BOOL
    user.GetWindowRgn.argtypes=[wintypes.HWND,wintypes.HANDLE];user.GetWindowRgn.restype=ctypes.c_int
    gdi.CreateRectRgn.argtypes=[ctypes.c_int]*4;gdi.CreateRectRgn.restype=wintypes.HANDLE
    gdi.PtInRegion.argtypes=[wintypes.HANDLE,ctypes.c_int,ctypes.c_int];gdi.PtInRegion.restype=wintypes.BOOL
    gdi.GetRgnBox.argtypes=[wintypes.HANDLE,ctypes.POINTER(wintypes.RECT)];gdi.GetRgnBox.restype=ctypes.c_int
    gdi.DeleteObject.argtypes=[wintypes.HANDLE];gdi.DeleteObject.restype=wintypes.BOOL
    root=w.QWidget();root.setAttribute(c.Qt.WA_DontShowOnScreen,True)
    root.resize(420,500);layout=w.QVBoxLayout(root)
    combo=LiquidComboBox();combo.addItems(["One","Two","Three","Four","Five"])
    layout.addWidget(combo)
    try:
        root.show();app.processEvents()
        for theme,width in (("liquid-dark",120),("liquid-light",175),("heritage",140),("liquid-dark",120)):
            apply_theme(root,theme);combo.setFixedWidth(width);app.processEvents()
            popup=combo.view().window()
            popup.setAttribute(c.Qt.WA_DontShowOnScreen,True)
            combo.showPopup();app.processEvents()
            hwnd=wintypes.HWND(int(popup.winId()))
            assert not user.IsWindowVisible(hwnd),"the proof window must remain hidden"
            region=gdi.CreateRectRgn(0,0,0,0)
            try:
                kind=user.GetWindowRgn(hwnd,region)
                bounds=wintypes.RECT()
                gdi.GetRgnBox(region,ctypes.byref(bounds))
                points=[(bounds.left,bounds.top),(bounds.right-1,bounds.top),
                        (bounds.left,bounds.bottom-1),(bounds.right-1,bounds.bottom-1)]
                assert kind==3 and all(not gdi.PtInRegion(region,*pos) for pos in points),(kind,points)
                assert gdi.PtInRegion(region,(bounds.left+bounds.right)//2,(bounds.top+bounds.bottom)//2)
                assert not popup.mask().isEmpty()
                print("native region PASS",theme,width,"rect",bounds.left,bounds.top,bounds.right,bounds.bottom)
            finally:gdi.DeleteObject(region)
            combo.hidePopup();app.processEvents()
    finally:root.close()


if __name__=="__main__":main()
