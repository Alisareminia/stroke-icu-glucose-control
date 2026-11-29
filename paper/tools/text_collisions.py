"""Text-collision check for matplotlib figures (used by make_paper_figures.py before every save).

Measures the rendered bounding box of every visible text object in a figure (titles, labels, tick labels,
annotations, legends) and reports
  1. any two text boxes that overlap by more than a small tolerance, and
  2. any text that extends outside the saved figure area.
Rotated text uses its rotated bounding box. Returns a list of human-readable problems (empty = clean)."""
import matplotlib.text as mtext

def _texts(fig):
    """Visible, non-empty text objects that are actually drawn. Tick labels are taken only from the ticks the axis
    draws (matplotlib keeps unused tick-label objects for ticks outside the view, which are never rendered)."""
    tick_labels = set()
    for ax in fig.axes:
        for axis in (ax.xaxis, ax.yaxis):
            for tk in axis.get_major_ticks() + axis.get_minor_ticks():
                tick_labels.update({id(tk.label1), id(tk.label2)})
    out = []
    for t in fig.findobj(mtext.Text):
        if id(t) in tick_labels or not t.get_visible() or not t.get_text().strip() or t.get_alpha() == 0:
            continue
        ax = t.axes
        if ax is not None and not ax.get_visible():
            continue
        out.append(t)
    for ax in fig.axes:
        if not ax.get_visible() or not ax.axison:
            continue
        for axis in (ax.xaxis, ax.yaxis):
            if not axis.get_visible():
                continue
            for tk in axis._update_ticks():          # the ticks that are drawn, inside the view interval
                for lab, on in ((tk.label1, tk.label1.get_visible()), (tk.label2, tk.label2.get_visible())):
                    if on and lab.get_text().strip():
                        out.append(lab)
    return out

def check(fig, tol_px=1.5):
    fig.canvas.draw()
    r = fig.canvas.get_renderer()
    items = []
    for t in _texts(fig):
        try:
            bb = t.get_window_extent(r)
        except Exception:
            continue
        if bb.width < 1 or bb.height < 1:
            continue
        items.append((t, bb))
    probs = []
    for i in range(len(items)):
        ti, bi = items[i]
        for j in range(i + 1, len(items)):
            tj, bj = items[j]
            ox = min(bi.x1, bj.x1) - max(bi.x0, bj.x0); oy = min(bi.y1, bj.y1) - max(bi.y0, bj.y0)
            if ox > tol_px and oy > tol_px:
                probs.append(f"overlap: {ti.get_text()[:40]!r} <-> {tj.get_text()[:40]!r} ({ox:.0f}x{oy:.0f} px)")
    W, H = fig.bbox.width, fig.bbox.height
    for t, b in items:
        if b.x0 < -tol_px or b.y0 < -tol_px or b.x1 > W + tol_px or b.y1 > H + tol_px:
            probs.append(f"outside the {W / fig.dpi * 25.4:.0f}-mm canvas: {t.get_text()[:40]!r}")
    return probs
