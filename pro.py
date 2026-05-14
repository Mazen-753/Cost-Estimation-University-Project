import tkinter as tk
from tkinter import ttk, messagebox
import math

# Color Palette
BG        = "#0F1117"
PANEL     = "#1A1D27"
CARD      = "#22263A"
ACCENT    = "#4F8EF7"
TEXT      = "#E8EAF6"
MUTED     = "#6B7280"
SUCCESS   = "#10B981"
BORDER    = "#2D3150"
WHITE     = "#FFFFFF"
INPUT_BG  = "#2A2F47"

FONT_TITLE  = ("Segoe UI", 22, "bold")
FONT_HEAD   = ("Segoe UI", 13, "bold")
FONT_LABEL  = ("Segoe UI", 10)
FONT_RESULT = ("Segoe UI", 14, "bold")
FONT_BTN    = ("Segoe UI", 11, "bold")
FONT_TAB    = ("Segoe UI", 10, "bold")


#  CALCULATION LOGIC

def calc_loc(loc, productivity, burdened_labour_rate):
    effort       = loc / productivity
    cost_per_loc = burdened_labour_rate / productivity
    total_cost   = effort * burdened_labour_rate
    return effort, cost_per_loc, total_cost

def calc_function_points(rows, sigma_fi, productivity, salary):
    ufc = 0
    est_counts, fp_counts = [], []
    for opt, likely, pessim, w in rows:
        est  = (opt + 4*likely + pessim) / 6.0
        fp_c = est * w
        est_counts.append(round(est, 2))
        fp_counts.append(round(fp_c, 2))
        ufc += fp_c
    caf        = 0.65 + 0.01 * sigma_fi
    fp         = ufc * caf
    effort     = fp / productivity
    cost_per_fp= salary / productivity
    total_cost = effort * salary
    return ufc, caf, fp, effort, cost_per_fp, total_cost, est_counts, fp_counts

def calc_object_points(rows, reuse_pct, productivity, salary):
    WEIGHTS = {
        "Screen":        {"Simple": 1, "Medium": 2,  "Difficult": 3},
        "Report":        {"Simple": 2, "Medium": 5,  "Difficult": 8},
        "3GL Component": {"Simple": 0, "Medium": 0,  "Difficult": 10},
    }
    op = 0
    details = []
    for ctype, count, cx in rows:
        w   = WEIGHTS[ctype][cx]
        pts = count * w
        op += pts
        details.append((ctype, count, cx, w, pts))
    nop    = op * (1 - reuse_pct / 100.0)
    effort = nop / productivity if productivity > 0 else 0
    cost   = effort * salary
    return op, nop, effort, cost, details

def calc_cocomo_basic(kloc, mode, M=1.0):
    """COCOMO 81 Basic"""
    params = {
        "Organic":       (2.4, 1.05, 2.5, 0.38),
        "Semi-detached": (3.0, 1.12, 2.5, 0.35),
        "Embedded":      (3.6, 1.20, 2.5, 0.32),
    }
    a, b, c, d = params[mode]
    effort   = a * (kloc ** b) * M
    duration = c * (effort ** d)
    return effort, duration
 
def calc_cocomo2_early(kloc, sf_values, cost_drivers, asloc=0, at_pct=0, atprod=1):
    """COCOMO II Early Design: PM = A * Size^B * M + PM_m"""
    A  = 2.5
    B  = 1.01 + 0.01 * sum(sf_values)
    M  = 1.0
    for v in cost_drivers:
        M *= v
    pm_m   = (asloc * (at_pct / 100.0)) / atprod if atprod > 0 else 0
    effort = A * (kloc ** B) * M + pm_m
    return effort, B, M, pm_m
 
def calc_cocomo2_proto(nop, reuse_pct, prod):
    """COCOMO II Early Prototyping: PM = NOP*(1-%reuse/100) / PROD"""
    return (nop * (1 - reuse_pct / 100.0)) / prod if prod > 0 else 0

def calc_use_case_points(uaw, uucw, tf, efs, prod, salary):
    uucp   = uaw + uucw
    tcf = 0.6 + (0.01 * tf)
    ef = 1.4 - (0.03 * efs)
    ucp    = uucp * tcf * ef
    effort = ucp * prod
    cost   = effort * salary
    return ucp, effort, cost


#  HELPER WIDGETS

def make_entry(parent, label, default="", width=18):
    row = tk.Frame(parent, bg=CARD)
    row.pack(fill="x", pady=5)
    tk.Label(row, text=label, bg=CARD, fg=TEXT,
             font=FONT_LABEL, anchor="w", width=28).pack(side="left")
    var = tk.StringVar(value=default)
    tk.Entry(row, textvariable=var, width=width,
             bg=INPUT_BG, fg=WHITE, insertbackground=WHITE,
             relief="flat", font=FONT_LABEL,
             highlightthickness=1, highlightcolor=ACCENT,
             highlightbackground=BORDER).pack(side="left", ipady=5, padx=(4, 0))
    return var

def make_combo(parent, label, options, default=None, width=18):
    row = tk.Frame(parent, bg=CARD)
    row.pack(fill="x", pady=5)
    tk.Label(row, text=label, bg=CARD, fg=TEXT,
             font=FONT_LABEL, anchor="w", width=28).pack(side="left")
    var = tk.StringVar(value=default or options[0])
    ttk.Combobox(row, textvariable=var, values=options,
                 width=width-2, state="readonly",
                 font=FONT_LABEL).pack(side="left", ipady=4, padx=(4, 0))
    return var

def result_card(parent, effort, cost, extra_lines=None):
    for w in parent.winfo_children():
        w.destroy()
    frame = tk.Frame(parent, bg=PANEL, bd=0,
                     highlightthickness=1, highlightbackground=ACCENT)
    frame.pack(fill="x", padx=0, pady=12)
    tk.Label(frame, text="📊  Results", bg=PANEL, fg=ACCENT,
             font=FONT_HEAD).pack(anchor="w", padx=16, pady=(12, 4))
    if extra_lines:
        for k, v in extra_lines:
            row = tk.Frame(frame, bg=PANEL)
            row.pack(fill="x", padx=16, pady=2)
            tk.Label(row, text=k, bg=PANEL, fg=MUTED,
                     font=FONT_LABEL).pack(side="left")
            tk.Label(row, text=str(v), bg=PANEL, fg=TEXT,
                     font=FONT_LABEL).pack(side="right")
    tk.Frame(frame, bg=BORDER, height=1).pack(fill="x", padx=16, pady=8)
    for k, v in [("Effort", f"{effort:.2f}  person-months"),
                 ("Cost",   f"${cost:,.2f}")]:
        row = tk.Frame(frame, bg=PANEL)
        row.pack(fill="x", padx=16, pady=4)
        tk.Label(row, text=k, bg=PANEL, fg=MUTED,
                 font=FONT_LABEL).pack(side="left")
        tk.Label(row, text=v, bg=PANEL, fg=SUCCESS,
                 font=FONT_RESULT).pack(side="right")
    tk.Frame(frame, bg=PANEL, height=12).pack()


#  TABS

def tab_loc(nb):
    f = tk.Frame(nb, bg=CARD, padx=20, pady=16)
    tk.Label(f, text="Lines of Code (LOC)", bg=CARD, fg=ACCENT,
             font=FONT_HEAD).pack(anchor="w", pady=(0, 10))

    loc_var  = make_entry(f, "Total Lines of Code (LOC)", "33200")
    lab_rate = make_entry(f, "Burdened Labour Rate / Month ($)", "8000")
    prod_var = make_entry(f, "Productivity (LOC / person-month)", "620")

    res = tk.Frame(f, bg=CARD)
    res.pack(fill="x")

    def calculate():
        try:
            effort, cost_per_loc, total_cost = calc_loc(
                float(loc_var.get()),
                float(prod_var.get()),
                float(lab_rate.get()))
            result_card(res, effort, total_cost,
                        extra_lines=[("Cost per LOC ($)", f"${cost_per_loc:.4f}")])
        except Exception as ex:
            messagebox.showerror("Error", str(ex))

    tk.Button(f, text="⚡  Calculate", command=calculate,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=10)
    return f

def tab_fp(nb):
    outer  = tk.Frame(nb, bg=CARD)
    canvas = tk.Canvas(outer, bg=CARD, highlightthickness=0)
    sb     = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    f = tk.Frame(canvas, bg=CARD, padx=20, pady=16)
    win_id = canvas.create_window((0, 0), window=f, anchor="nw")

    def on_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
    def on_canvas_resize(e):
        canvas.itemconfig(win_id, width=e.width)
    f.bind("<Configure>", on_configure)
    canvas.bind("<Configure>", on_canvas_resize)
    def _scroll(e):
        canvas.yview_scroll(int(-1*(e.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _scroll)

    tk.Label(f, text="Function Points (FP)  —  PERT Method",
             bg=CARD, fg=ACCENT, font=FONT_HEAD).pack(anchor="w", pady=(0, 6))
    tk.Label(f, text="Est Count = (Optimistic + 4×Likely + Pessimistic) / 6\n"
                     "FP = UFC × (0.65 + 0.01 × ΣFi)",
             bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))
    tk.Label(f,
             text="Parameter                Simple   Avg   Complex\n"
                  "Inputs                      3      4        6\n"
                  "Outputs                     4      5        7\n"
                  "Inquiries                   3      4        6\n"
                  "Files                       7     10       15\n"
                  "External Interfaces         5      7       10",
             bg=CARD, fg=MUTED, font=("Consolas", 10),
             justify="left").pack(anchor="w", pady=(0, 10))

    HDR_BG = "#1A1D27"
    hdr = tk.Frame(f, bg=HDR_BG)
    hdr.pack(fill="x", pady=(0, 2))
    for col, w in [("Info Domain", 18), ("Optimistic", 9),
                   ("Likely", 9), ("Pessimistic", 9), ("Weight", 7)]:
        tk.Label(hdr, text=col, bg=HDR_BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold"), width=w,
                 anchor="center").pack(side="left", padx=2, pady=4)

    DOMAINS = [
        ("# of Inputs",              "22", "26", "30", "4"),
        ("# of Outputs",             "16", "18", "20", "5"),
        ("# of Inquiries",           "16", "21", "26", "4"),
        ("# of Files",               "4",  "5",  "6",  "10"),
        ("# of External Interfaces", "1",  "2",  "3",  "7"),
    ]
    domain_vars = []
    for label, d_opt, d_lk, d_ps, d_w in DOMAINS:
        row = tk.Frame(f, bg=CARD)
        row.pack(fill="x", pady=2)
        tk.Label(row, text=label, bg=CARD, fg=TEXT,
                 font=FONT_LABEL, width=18, anchor="w").pack(side="left", padx=2)
        vars_row = []
        for default, w in [(d_opt, 9), (d_lk, 9), (d_ps, 9), (d_w, 7)]:
            var = tk.StringVar(value=default)
            tk.Entry(row, textvariable=var, width=w,
                     bg=INPUT_BG, fg=WHITE, insertbackground=WHITE,
                     relief="flat", font=FONT_LABEL,
                     highlightthickness=1, highlightcolor=ACCENT,
                     highlightbackground=BORDER).pack(side="left", ipady=4, padx=2)
            vars_row.append(var)
        domain_vars.append(vars_row)

    tk.Frame(f, bg=BORDER, height=1).pack(fill="x", pady=10)
    tk.Label(f, text="Complexity Factors (ΣFi)",
             bg=CARD, fg=TEXT, font=FONT_HEAD).pack(anchor="w", pady=(0, 4))
    tk.Label(f, text="Enter the sum of all 14 Fi values  (each Fi = 0..5,  max ΣFi = 70)",
             bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 6))
    sigma_var = make_entry(f, "ΣFi  (sum of 14 factors)", "52")
    tk.Frame(f, bg=BORDER, height=1).pack(fill="x", pady=10)

    prod_var = make_entry(f, "Productivity (FP / person-month)", "6.5")
    sal_var  = make_entry(f, "Avg Salary / Month ($)", "8000")

    res = tk.Frame(f, bg=CARD)
    res.pack(fill="x")

    def calculate():
        try:
            rows = [(float(v[0].get()), float(v[1].get()),
                     float(v[2].get()), float(v[3].get()))
                    for v in domain_vars]
            sigma_fi     = float(sigma_var.get())
            productivity = float(prod_var.get())
            salary       = float(sal_var.get())
            if not (0 <= sigma_fi <= 70):
                messagebox.showwarning("Warning", "ΣFi should be between 0 and 70.")
            ufc, caf, fp, effort, cost_per_fp, total_cost, _, _ = \
                calc_function_points(rows, sigma_fi, productivity, salary)
            result_card(res, effort, total_cost, extra_lines=[
                ("UFC (Unadjusted Function Count)", f"{ufc:.2f}"),
                ("CAF  (0.65 + 0.01 × ΣFi)",       f"{caf:.4f}"),
                ("FP  = UFC × CAF",                 f"{fp:.2f}"),
                ("Cost per FP",                     f"${cost_per_fp:.2f}"),
            ])
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers in all fields.")
        except Exception as ex:
            messagebox.showerror("Error", str(ex))

    tk.Button(f, text="⚡  Calculate", command=calculate,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=10)
    return outer

def tab_op(nb):
    outer  = tk.Frame(nb, bg=CARD)
    canvas = tk.Canvas(outer, bg=CARD, highlightthickness=0)
    sb     = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    f = tk.Frame(canvas, bg=CARD, padx=20, pady=16)
    win_id = canvas.create_window((0, 0), window=f, anchor="nw")

    def on_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
    def on_canvas_resize(e):
        canvas.itemconfig(win_id, width=e.width)
    f.bind("<Configure>", on_configure)
    canvas.bind("<Configure>", on_canvas_resize)
    def _scroll(e):
        canvas.yview_scroll(int(-1*(e.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _scroll)

    tk.Label(f, text="Object Points (OP)", bg=CARD, fg=ACCENT,
             font=FONT_HEAD).pack(anchor="w", pady=(0, 4))
    tk.Label(f,
             text="OP = Σ(Count × Weight)   |   NOP = OP × (1 - %reuse/100)\n"
                  "Effort = NOP / Productivity   |   Cost = Effort × Salary",
             bg=CARD, fg=MUTED, font=("Segoe UI", 9)).pack(anchor="w", pady=(0, 10))

    ref = tk.Frame(f, bg="#1A1D27", padx=10, pady=8)
    ref.pack(fill="x", pady=(0, 10))
    tk.Label(ref, text="Weight Table:", bg="#1A1D27", fg=MUTED,
             font=("Segoe UI", 9, "bold")).grid(row=0, column=0, columnspan=4, sticky="w")
    for c, h in enumerate(["Component", "Simple", "Medium", "Complex"]):
        tk.Label(ref, text=h, bg="#1A1D27", fg=MUTED,
                 font=("Segoe UI", 8, "bold"), width=14,
                 anchor="center").grid(row=1, column=c, padx=4, pady=2)
    for r, row_d in enumerate([("Screen", "1", "2", "3"),
                                ("Report", "2", "5", "8"),
                                ("3GL Component", "—", "—", "10")], start=2):
        for c, val in enumerate(row_d):
            tk.Label(ref, text=val, bg="#1A1D27", fg=TEXT,
                     font=("Segoe UI", 8), width=14,
                     anchor="center").grid(row=r, column=c, padx=4, pady=1)

    tk.Label(f, text="Components", bg=CARD, fg=TEXT,
             font=FONT_HEAD).pack(anchor="w", pady=(6, 4))
    HDR_BG = "#1A1D27"
    hdr = tk.Frame(f, bg=HDR_BG)
    hdr.pack(fill="x", pady=(0, 2))
    for col, w in [("Type", 16), ("Count", 8), ("Complexity", 12)]:
        tk.Label(hdr, text=col, bg=HDR_BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold"), width=w,
                 anchor="center").pack(side="left", padx=2, pady=4)

    DEFAULT_ROWS = [
        ("Screen",        "120", "Simple"),
        ("Screen",        "80", "Medium"),
        ("Screen",        "40", "Difficult"),
        ("Report",        "30", "Medium"),
        ("Report",        "25", "Difficult"),
        ("3GL Component", "10", "Difficult"),
    ]
    component_vars = []
    rows_frame = tk.Frame(f, bg=CARD)
    rows_frame.pack(fill="x")

    def add_row(default_type="Screen", default_count="1", default_cx="Simple"):
        row = tk.Frame(rows_frame, bg=CARD)
        row.pack(fill="x", pady=2)
        type_var = tk.StringVar(value=default_type)
        cnt_var  = tk.StringVar(value=default_count)
        cx_var   = tk.StringVar(value=default_cx)
        ttk.Combobox(row, textvariable=type_var,
                     values=["Screen", "Report", "3GL Component"],
                     width=14, state="readonly",
                     font=FONT_LABEL).pack(side="left", ipady=4, padx=2)
        tk.Entry(row, textvariable=cnt_var, width=8,
                 bg=INPUT_BG, fg=WHITE, insertbackground=WHITE,
                 relief="flat", font=FONT_LABEL,
                 highlightthickness=1, highlightcolor=ACCENT,
                 highlightbackground=BORDER).pack(side="left", ipady=4, padx=2)
        ttk.Combobox(row, textvariable=cx_var,
                     values=["Simple", "Medium", "Complex"],
                     width=10, state="readonly",
                     font=FONT_LABEL).pack(side="left", ipady=4, padx=2)
        def remove():
            component_vars.remove((type_var, cnt_var, cx_var))
            row.destroy()
        tk.Button(row, text="✕", command=remove,
                  bg="#3B1F2B", fg="#F87171",
                  font=("Segoe UI", 9, "bold"),
                  relief="flat", cursor="hand2",
                  padx=6).pack(side="left", padx=4)
        component_vars.append((type_var, cnt_var, cx_var))

    for dt, dc, dcx in DEFAULT_ROWS:
        add_row(dt, dc, dcx)

    tk.Button(f, text="＋  Add Row", command=add_row,
              bg=CARD, fg=ACCENT, font=("Segoe UI", 10, "bold"),
              relief="flat", cursor="hand2", padx=12, pady=4,
              highlightthickness=1, highlightbackground=ACCENT
              ).pack(anchor="w", pady=8)

    tk.Frame(f, bg=BORDER, height=1).pack(fill="x", pady=6)

    reuse_var = make_entry(f, "% Reuse  (0 if none)", "0")
    prod_var  = make_combo(f, "Developer Experience / Productivity",
                           ["Very Low  →  4 NOP/month",
                            "Low       →  7 NOP/month",
                            "Nominal   → 13 NOP/month",
                            "High      → 25 NOP/month",
                            "Very High → 50 NOP/month"],
                           default="Very High → 50 NOP/month")
    sal_var   = make_entry(f, "Avg Salary / Month ($)", "3000")

    PROD_MAP = {
        "Very Low  →  4 NOP/month":   4,
        "Low       →  7 NOP/month":   7,
        "Nominal   → 13 NOP/month":  13,
        "High      → 25 NOP/month":  25,
        "Very High → 50 NOP/month":  50,
    }

    res = tk.Frame(f, bg=CARD)
    res.pack(fill="x")

    def calculate():
        try:
            if not component_vars:
                messagebox.showwarning("Warning", "Add at least one component row.")
                return
            rows = [(tv.get(), int(cv.get()), xv.get())
                    for tv, cv, xv in component_vars]
            reuse  = float(reuse_var.get())
            prod   = PROD_MAP.get(prod_var.get(), 13)
            salary = float(sal_var.get())
            op, nop, effort, cost, _ = calc_object_points(rows, reuse, prod, salary)
            result_card(res, effort, cost, extra_lines=[
                ("Object Points (OP)",         f"{op:.2f}"),
                (f"NOP  (reuse={reuse:.0f}%)", f"{nop:.2f}"),
                ("Productivity",               f"{prod} NOP/month"),
            ])
        except ValueError:
            messagebox.showerror("Error", "Please enter valid numbers.")
        except Exception as ex:
            messagebox.showerror("Error", str(ex))

    tk.Button(f, text="⚡  Calculate", command=calculate,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=10)
    return outer

def tab_cocomo(nb):
    # scrollable outer
    outer  = tk.Frame(nb, bg=CARD)
    canvas = tk.Canvas(outer, bg=CARD, highlightthickness=0)
    sb     = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    f = tk.Frame(canvas, bg=CARD, padx=20, pady=16)
    win_id = canvas.create_window((0, 0), window=f, anchor="nw")
    def on_cfg(e): canvas.configure(scrollregion=canvas.bbox("all"))
    def on_resize(e): canvas.itemconfig(win_id, width=e.width)
    f.bind("<Configure>", on_cfg)
    canvas.bind("<Configure>", on_resize)
    def _scroll(e): canvas.yview_scroll(int(-1*(e.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _scroll)
 
    tk.Label(f, text="COCOMO Models", bg=CARD, fg=ACCENT,
             font=FONT_HEAD).pack(anchor="w", pady=(0, 6))
 
    # ── inner sub-notebook ────────────────────────────────────────
    style2 = ttk.Style()
    style2.configure("Sub.TNotebook", background=CARD, borderwidth=0)
    style2.configure("Sub.TNotebook.Tab", background=PANEL, foreground=MUTED,
                     font=("Segoe UI", 9, "bold"), padding=[10, 5])
    style2.map("Sub.TNotebook.Tab",
               background=[("selected", "#2D3150")],
               foreground=[("selected", ACCENT)])
    sub_nb = ttk.Notebook(f, style="Sub.TNotebook")
    sub_nb.pack(fill="both", expand=True, pady=6)
 
    # ════════════════════════════════════════════════════
    #  SUB-TAB 1 — COCOMO 81 Basic
    # ════════════════════════════════════════════════════
    p1 = tk.Frame(sub_nb, bg=CARD, padx=16, pady=12)
    sub_nb.add(p1, text=" COCOMO 81 ")
 
    tk.Label(p1, text="PM = a × (KDSI)^b × M",
             bg=CARD, fg=MUTED, font=("Consolas", 10)).pack(anchor="w", pady=(0,8))
 
    # weight table
    ref1 = tk.Frame(p1, bg="#1A1D27", padx=8, pady=6)
    ref1.pack(fill="x", pady=(0, 10))
    for c, h in enumerate(["Mode", "a", "b", "c", "d"]):
        tk.Label(ref1, text=h, bg="#1A1D27", fg=MUTED,
                 font=("Segoe UI", 8, "bold"), width=12,
                 anchor="center").grid(row=0, column=c, padx=2, pady=2)
    for r, row_d in enumerate([("Organic",       "2.4","1.05","2.5","0.38"),
                                ("Semi-detached", "3.0","1.12","2.5","0.35"),
                                ("Embedded",      "3.6","1.20","2.5","0.32")], 1):
        for c, val in enumerate(row_d):
            tk.Label(ref1, text=val, bg="#1A1D27", fg=TEXT,
                     font=("Segoe UI", 8), width=12,
                     anchor="center").grid(row=r, column=c, padx=2, pady=1)
 
    kloc_v1  = make_entry(p1, "Size (KLOC)", "128")
    mode_v1  = make_combo(p1, "Project Mode",
                          ["Organic", "Semi-detached", "Embedded"])
    m_v1     = make_entry(p1, "M  (Cost Drivers product, default=1)", "1.0")
    sal_v1   = make_entry(p1, "Avg Salary / Month ($)", "3000")
 
    res1 = tk.Frame(p1, bg=CARD); res1.pack(fill="x")
 
    def calc81():
        try:
            effort, duration = calc_cocomo_basic(
                float(kloc_v1.get()), mode_v1.get(), float(m_v1.get()))
            cost = effort * float(sal_v1.get())
            result_card(res1, effort, cost, extra_lines=[
                ("Duration",     f"{duration:.2f}  months"),
                ("Mode",         mode_v1.get()),
                ("M multiplier", m_v1.get()),
            ])
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
 
    tk.Button(p1, text="⚡  Calculate", command=calc81,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=8)
 
    # ════════════════════════════════════════════════════
    #  SUB-TAB 2 — COCOMO II Early Design
    # ════════════════════════════════════════════════════
    p2 = tk.Frame(sub_nb, bg=CARD, padx=16, pady=12)
    sub_nb.add(p2, text=" COCOMO II Early Design ")
 
    tk.Label(p2, text="PM = 2.5 × Size^B × M + PM_m\n"
                      "B  = 1.01 + 0.01 × ΣSF\n"
                      "PM_m = (ASLOC × AT/100) / ATPROD",
             bg=CARD, fg=MUTED, font=("Consolas", 9),
             justify="left").pack(anchor="w", pady=(0, 10))
 
    # ── Scale Factors ─────────────────────────────────
    tk.Label(p2, text="Scale Factors (SF)  — each 0..6",
             bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0,4))
 
    SF_LABELS = [
        ("Precedentedness",            "4"),
        ("Development Flexibility",    "1"),
        ("Architecture/Risk Resolution","5"),
        ("Team Cohesion",              "3"),
        ("Process Maturity",           "3"),
    ]
    sf_vars = []
    HDR_BG = "#1A1D27"
    hdr2 = tk.Frame(p2, bg=HDR_BG)
    hdr2.pack(fill="x", pady=(0,2))
    for col, w in [("Scale Factor", 26), ("Value (0-6)", 10)]:
        tk.Label(hdr2, text=col, bg=HDR_BG, fg=MUTED,
                 font=("Segoe UI", 9, "bold"), width=w,
                 anchor="center").pack(side="left", padx=2, pady=3)
 
    for label, default in SF_LABELS:
        row = tk.Frame(p2, bg=CARD); row.pack(fill="x", pady=2)
        tk.Label(row, text=label, bg=CARD, fg=TEXT,
                 font=FONT_LABEL, width=26, anchor="w").pack(side="left", padx=2)
        var = tk.StringVar(value=default)
        tk.Entry(row, textvariable=var, width=10,
                 bg=INPUT_BG, fg=WHITE, insertbackground=WHITE,
                 relief="flat", font=FONT_LABEL,
                 highlightthickness=1, highlightcolor=ACCENT,
                 highlightbackground=BORDER).pack(side="left", ipady=4, padx=2)
        sf_vars.append(var)
 
    tk.Frame(p2, bg=BORDER, height=1).pack(fill="x", pady=8)
 
    # ── Cost Drivers ─────────────────────────────────
    tk.Label(p2, text="Cost Drivers (M) — enter each multiplier",
             bg=CARD, fg=TEXT, font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(0,4))
 
    CD_LABELS = [
        ("PERS  (Personnel Capability)",     "1.0"),
        ("RCPX  (Product Complexity)",       "1.0"),
        ("RUSE  (Required Reusability)",     "1.0"),
        ("PDIF  (Platform Difficulty)",      "1.0"),
        ("PREX  (Personnel Experience)",     "1.0"),
        ("FCIL  (Facilities)",               "1.0"),
        ("SCED  (Schedule Pressure)",        "1.0"),
    ]
    cd_vars = []
    for label, default in CD_LABELS:
        row = tk.Frame(p2, bg=CARD); row.pack(fill="x", pady=2)
        tk.Label(row, text=label, bg=CARD, fg=TEXT,
                 font=FONT_LABEL, width=30, anchor="w").pack(side="left", padx=2)
        var = tk.StringVar(value=default)
        tk.Entry(row, textvariable=var, width=8,
                 bg=INPUT_BG, fg=WHITE, insertbackground=WHITE,
                 relief="flat", font=FONT_LABEL,
                 highlightthickness=1, highlightcolor=ACCENT,
                 highlightbackground=BORDER).pack(side="left", ipady=4, padx=2)
        cd_vars.append(var)
 
    tk.Frame(p2, bg=BORDER, height=1).pack(fill="x", pady=8)
 
    kloc_v2  = make_entry(p2, "Size  (KLOC — manual code)", "128")
    asloc_v  = make_entry(p2, "ASLOC  (auto-generated LOC)", "0")
    at_v     = make_entry(p2, "AT  (% auto-translated)", "0")
    atprod_v = make_entry(p2, "ATPROD  (auto-gen productivity)", "1")
    sal_v2   = make_entry(p2, "Avg Salary / Month ($)", "3000")
 
    res2 = tk.Frame(p2, bg=CARD); res2.pack(fill="x")
 
    def calc_early():
        try:
            sf_vals = [float(v.get()) for v in sf_vars]
            cd_vals = [float(v.get()) for v in cd_vars]
            effort, B, M, pm_m = calc_cocomo2_early(
                float(kloc_v2.get()), sf_vals, cd_vals,
                float(asloc_v.get()), float(at_v.get()), float(atprod_v.get()))
            cost = effort * float(sal_v2.get())
            result_card(res2, effort, cost, extra_lines=[
                ("ΣSF", f"{sum(sf_vals):.2f}"),
                ("B  = 1.01 + 0.01×ΣSF", f"{B:.4f}"),
                ("M  (product of drivers)", f"{M:.4f}"),
                ("PM_m  (auto-gen part)", f"{pm_m:.2f}  person-months"),
            ])
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
 
    tk.Button(p2, text="⚡  Calculate", command=calc_early,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=8)
 
    # ════════════════════════════════════════════════════
    #  SUB-TAB 3 — COCOMO II Early Prototyping
    # ════════════════════════════════════════════════════
    p3 = tk.Frame(sub_nb, bg=CARD, padx=16, pady=12)
    sub_nb.add(p3, text=" Early Prototyping ")
 
    tk.Label(p3, text="PM = (NOP × (1 − %reuse/100)) / PROD",
             bg=CARD, fg=MUTED, font=("Consolas", 10)).pack(anchor="w", pady=(0, 10))
 
    nop_v    = make_entry(p3, "NOP  (New Object Points)", "50")
    reuse_v  = make_entry(p3, "% Reuse", "0")
    prod_v3  = make_combo(p3, "Developer Productivity (PROD)",
                          ["Very Low  →  4 NOP/month",
                           "Low       →  7 NOP/month",
                           "Nominal   → 13 NOP/month",
                           "High      → 25 NOP/month",
                           "Very High → 50 NOP/month"],
                          default="Nominal   → 13 NOP/month")
    sal_v3   = make_entry(p3, "Avg Salary / Month ($)", "3000")
 
    PROD_MAP3 = {
        "Very Low  →  4 NOP/month":   4,
        "Low       →  7 NOP/month":   7,
        "Nominal   → 13 NOP/month":  13,
        "High      → 25 NOP/month":  25,
        "Very High → 50 NOP/month":  50,
    }
 
    res3 = tk.Frame(p3, bg=CARD); res3.pack(fill="x")
 
    def calc_proto():
        try:
            prod   = PROD_MAP3.get(prod_v3.get(), 13)
            effort = calc_cocomo2_proto(
                float(nop_v.get()), float(reuse_v.get()), prod)
            cost   = effort * float(sal_v3.get())
            result_card(res3, effort, cost, extra_lines=[
                ("NOP",          nop_v.get()),
                ("% Reuse",      reuse_v.get()),
                ("Productivity", f"{prod} NOP/month"),
            ])
        except Exception as ex:
            messagebox.showerror("Error", str(ex))
 
    tk.Button(p3, text="⚡  Calculate", command=calc_proto,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=8)
 
    return outer

def tab_ucp(nb):
    outer  = tk.Frame(nb, bg=CARD)
    canvas = tk.Canvas(outer, bg=CARD, highlightthickness=0)
    sb     = ttk.Scrollbar(outer, orient="vertical", command=canvas.yview)
    canvas.configure(yscrollcommand=sb.set)
    sb.pack(side="right", fill="y")
    canvas.pack(side="left", fill="both", expand=True)
    f = tk.Frame(canvas, bg=CARD, padx=20, pady=16)
    win_id = canvas.create_window((0, 0), window=f, anchor="nw")

    def on_configure(e):
        canvas.configure(scrollregion=canvas.bbox("all"))
    def on_canvas_resize(e):
        canvas.itemconfig(win_id, width=e.width)
    f.bind("<Configure>", on_configure)
    canvas.bind("<Configure>", on_canvas_resize)
    def _scroll(e):
        canvas.yview_scroll(int(-1*(e.delta/120)), "units")
    canvas.bind_all("<MouseWheel>", _scroll)

    tk.Label(f, text="Use Case Points (UCP)", bg=CARD, fg=ACCENT,
             font=FONT_HEAD).pack(anchor="w", pady=(0, 10))
    tk.Label(f,
             text="UAW => simple = 1, Average = 2, Complex = 3 \n" \
             "UUCW => simple(<=3) = 5, Avergage(4-7) = 10, Complex(>=8) = 15 \n" \
             "UUCP = UAW + UUCW\n" \
             "TCF = 0.6 + (0.01 * TF)\n" \
             "EF = 1.4 - (0.03 * EF-Score\n" \
             "UCP = UUCP * TCF * EF\n" \
             "Effor = UCP / Productivity",
             bg=CARD, fg=MUTED, font=("Consolas", 10),
             justify="left").pack(anchor="w", pady=(0, 10))
    
    # def calc_use_case_points(uaw, uucw, tf, efs, prod, salary):
    uaw_var = make_entry(f, "Unadjusted Actor Weight (UAW)", "7")
    ucw_var = make_entry(f, "Unadjusted Use-Case Weight (UCW)", "30")
    tf_var = make_entry(f, "Technical Factor (TF)", "30")
    ef_var = make_entry(f, "Environmental Factor Score (EFS)", "20")
    prod = make_entry(f, "Productivity (person/month)", "20")
    sal_var = make_entry(f, "Avg Salary / Month ($)", "3000")

    res = tk.Frame(f, bg=CARD)
    res.pack(fill="x")

    def calculate():
        try:
            ucp, effort, cost = calc_use_case_points(
                float(uaw_var.get()), float(ucw_var.get()),
                float(tf_var.get()), float(ef_var.get()),float(prod.get()),
                float(sal_var.get()))
            
            result_card(res, effort, cost, extra_lines=[
                ("UCP (Final Use Case Point)", f"{ucp:.2f}"),
            ])
        except Exception as ex:
            messagebox.showerror("Error", str(ex))

    tk.Button(f, text="⚡  Calculate", command=calculate,
              bg=ACCENT, fg=WHITE, font=FONT_BTN,
              relief="flat", cursor="hand2", padx=20, pady=8).pack(pady=10)
    return outer


# ══════════════════════════════════════════════════════════════════
#  MAIN WINDOW
# ══════════════════════════════════════════════════════════════════

def main():
    root = tk.Tk()
    root.title("Software Cost & Effort Estimator")
    root.geometry("680x720")
    root.configure(bg=BG)
    root.resizable(True, True)

    header = tk.Frame(root, bg=BG, pady=18)
    header.pack(fill="x", padx=28)
    tk.Label(header, text="💻  Software Cost Estimator",
             bg=BG, fg=WHITE, font=FONT_TITLE).pack(anchor="w")
    tk.Label(header, text="Calculate Effort & Cost using 5 estimation methods",
             bg=BG, fg=MUTED, font=("Segoe UI", 10)).pack(anchor="w", pady=(2, 0))
    tk.Frame(root, bg=BORDER, height=1).pack(fill="x")

    style = ttk.Style()
    style.theme_use("clam")
    style.configure("Custom.TNotebook", background=BG, borderwidth=0)
    style.configure("Custom.TNotebook.Tab", background=PANEL, foreground=MUTED,
                    font=FONT_TAB, padding=[14, 8], borderwidth=0)
    style.map("Custom.TNotebook.Tab",
              background=[("selected", CARD)],
              foreground=[("selected", ACCENT)])

    nb = ttk.Notebook(root, style="Custom.TNotebook")
    nb.pack(fill="both", expand=True)

    for title, frame in [
        ("  LOC  ",    tab_loc(nb)),
        ("  FP  ",     tab_fp(nb)),
        ("  OP  ",     tab_op(nb)),
        ("  COCOMO  ", tab_cocomo(nb)),
        ("  UCP  ",    tab_ucp(nb)),
    ]:
        nb.add(frame, text=title)

    footer = tk.Frame(root, bg=BG, pady=8)
    footer.pack(fill="x")
    tk.Label(footer, text="Group Project  •  Software Engineering  •  2025",
             bg=BG, fg=MUTED, font=("Segoe UI", 9)).pack()

    root.mainloop()


if __name__ == "__main__":
    main()