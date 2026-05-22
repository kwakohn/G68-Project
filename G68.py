# -*- coding: utf-8 -*-
"""
Created on Wed May 20 18:02:50 2026

@author: kwako
"""

import tkinter as tk
from tkinter import messagebox, ttk
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import string

class ProfessionalBeamApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Structural Lab: Pro Analysis (Internal Hinges & Moments)")
        self.root.geometry("1450x920")

        self.spans = [] 
        self.supports = [] 
        self.grid_size = 20
        self.last_x = None
        self.node_count = 0  
        self.point_load_count = 0 
        self.p_load_coords = [] 
        # Track canvas IDs for undoing visuals
        self.history_ids = [] 

        self.left_frame = tk.Frame(root)
        self.left_frame.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        
        self.right_frame = tk.LabelFrame(root, text="ANALYSIS REPORT", font=('Arial', 10, 'bold'), padx=10, pady=10)
        self.right_frame.pack(side=tk.RIGHT, fill=tk.Y, padx=10, pady=10)

        self.toolbar = tk.Frame(self.left_frame, bg="#f0f2f5", pady=10)
        self.toolbar.pack(side=tk.TOP, fill=tk.X)

        tk.Label(self.toolbar, text="Support:", bg="#f0f2f5", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        self.supp_type = ttk.Combobox(self.toolbar, values=["Pinned", "Roller", "Fixed", "Hinge", "None"], width=10)
        self.supp_type.set("Pinned")
        self.supp_type.pack(side=tk.LEFT, padx=5)

        tk.Label(self.toolbar, text="Load:", bg="#f0f2f5").pack(side=tk.LEFT, padx=5)
        self.load_type = ttk.Combobox(self.toolbar, values=["UDL", "Point", "Moment"], width=7)
        self.load_type.set("UDL")
        self.load_type.pack(side=tk.LEFT, padx=5)

        tk.Label(self.toolbar, text="Mag:", bg="#f0f2f5").pack(side=tk.LEFT, padx=2)
        self.load_val = tk.Entry(self.toolbar, width=6)
        self.load_val.insert(0, "10")
        self.load_val.pack(side=tk.LEFT, padx=5)

        tk.Label(self.toolbar, text="Pos:", bg="#f0f2f5").pack(side=tk.LEFT, padx=2)
        self.load_pos = tk.Entry(self.toolbar, width=4)
        self.load_pos.insert(0, "2")
        self.load_pos.pack(side=tk.LEFT, padx=5)

        tk.Label(self.toolbar, text="UDL Len:", bg="#f0f2f5").pack(side=tk.LEFT, padx=2)
        self.load_len = tk.Entry(self.toolbar, width=4)
        self.load_len.insert(0, "2")
        self.load_len.pack(side=tk.LEFT, padx=5)

        tk.Button(self.toolbar, text="ADD LOAD", command=self.add_load, bg="#0056b3", fg="white", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=10)
        
        # --- NEW UNDO BUTTON ---
        tk.Button(self.toolbar, text="UNDO", command=self.undo, bg="#6c757d", fg="white", font=('Arial', 9, 'bold')).pack(side=tk.LEFT, padx=5)
        
        tk.Button(self.toolbar, text="SOLVE", command=self.solve, bg="#1e7e34", fg="white", width=10, font=('Arial', 9, 'bold')).pack(side=tk.RIGHT, padx=10)
        tk.Button(self.toolbar, text="Clear All", command=self.reset).pack(side=tk.RIGHT, padx=5)

        self.canvas = tk.Canvas(self.left_frame, bg="white", height=260, highlightthickness=1, highlightbackground="#ccc")
        self.canvas.pack(fill=tk.X, padx=20, pady=10)
        self.draw_grid()
        self.canvas.bind("<Button-1>", self.on_canvas_click)

        self.fig, (self.ax_shear, self.ax_moment) = plt.subplots(2, 1, figsize=(8, 8))
        self.fig.patch.set_facecolor('white')
        self.plot_canvas = FigureCanvasTkAgg(self.fig, master=self.left_frame)
        self.plot_canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)

        self.report_box = tk.Text(self.right_frame, width=50, font=('Courier New', 10), state=tk.DISABLED)
        self.report_box.pack(fill=tk.BOTH, expand=True)

    def draw_grid(self):
        for i in range(0, 1400, self.grid_size):
            self.canvas.create_line(i, 0, i, 260, fill="#dcdcdc", width=1)
        self.canvas.create_line(0, 100, 1400, 100, fill="#222", width=3)

    def undo(self):
        """Removes the last added element (Support/Span or Load)"""
        if not self.history_ids:
            return

        last_action = self.history_ids.pop()
        
        # Remove canvas items associated with this action
        for item_id in last_action['canvas_items']:
            self.canvas.delete(item_id)
        
        if last_action['type'] == 'node':
            self.supports.pop()
            self.node_count -= 1
            if self.spans:
                self.spans.pop()
            
            # Reset last_x to the previous support's x position
            if self.supports:
                self.last_x = self.supports[-1]['x']
            else:
                self.last_x = None
                
        elif last_action['type'] == 'load':
            # Remove from logic
            load_info = last_action['info']
            span = self.spans[-1]
            span['loads'].pop()
            if load_info['type'] == "Point":
                self.point_load_count -= 1
                self.p_load_coords.pop()
        
        # Clear plots if structure changed
        self.ax_shear.clear()
        self.ax_moment.clear()
        self.plot_canvas.draw()

    def on_canvas_click(self, event):
        snap_x = round(event.x / self.grid_size) * self.grid_size
        s_type = self.supp_type.get()
        label = string.ascii_uppercase[self.node_count] if self.node_count < 26 else str(self.node_count)
        
        current_action_items = []

        if self.last_x is None:
            self.last_x = snap_x
            self.supports.append({'x': snap_x, 'type': s_type, 'label': label, 'pos_m': 0})
            current_action_items.extend(self.draw_node(snap_x, s_type, label))
            self.node_count += 1
            self.history_ids.append({'type': 'node', 'canvas_items': current_action_items})
        else:
            L = (snap_x - self.last_x) / self.grid_size
            if L <= 0: return
            prev_pos = self.supports[-1]['pos_m']
            self.spans.append({'L': L, 'loads': []})
            self.supports.append({'x': snap_x, 'type': s_type, 'label': label, 'pos_m': prev_pos + L})
            
            line = self.canvas.create_line(self.last_x, 100, snap_x, 100, fill="#007bff", width=5)
            text = self.canvas.create_text((self.last_x + snap_x)/2, 115, text=f"{L}m", font=("Arial", 10, "bold"), fill="black")
            current_action_items.extend([line, text])
            current_action_items.extend(self.draw_node(snap_x, s_type, label))
            
            self.last_x = snap_x
            self.node_count += 1
            self.history_ids.append({'type': 'node', 'canvas_items': current_action_items})

    def draw_node(self, x, s_type, label):
        items = []
        if s_type == "Pinned":
            items.append(self.canvas.create_polygon(x, 100, x-12, 118, x+12, 118, fill="#444", outline="black"))
        elif s_type == "Roller":
            items.append(self.canvas.create_oval(x-9, 102, x+9, 120, fill="white", outline="black", width=2))
            items.append(self.canvas.create_line(x-15, 120, x+15, 120, fill="black", width=2))
        elif s_type == "Fixed":
            items.append(self.canvas.create_rectangle(x-6, 60, x+6, 140, fill="#111"))
        elif s_type == "Hinge":
            items.append(self.canvas.create_oval(x-7, 93, x+7, 107, fill="white", outline="black", width=2))
        items.append(self.canvas.create_text(x, 175, text=label, font=("Arial", 12, "bold"), fill="#0056b3"))
        return items

    def add_load(self):
        if not self.spans: return
        try:
            val, pos, length = float(self.load_val.get()), float(self.load_pos.get()), float(self.load_len.get())
            l_type = self.load_type.get()
            span = self.spans[-1]
            if pos > span['L']: return

            span['loads'].append({'type': l_type, 'v': val, 'a': pos, 'len': length})
            start_x = self.last_x - (span['L'] * self.grid_size)
            current_load_items = []
            
            if l_type == "UDL":
                lx_s, lx_e = start_x + (pos*self.grid_size), start_x + ((pos+length)*self.grid_size)
                current_load_items.append(self.canvas.create_rectangle(lx_s, 90, lx_e, 98, fill="#ffc107", outline="black"))
                current_load_items.append(self.canvas.create_text((lx_s+lx_e)/2, 80, text=f"{val}kN/m", font=("Arial", 9, "bold")))
            elif l_type == "Point":
                self.point_load_count += 1
                p_id = f"P{self.point_load_count}"
                px = start_x + (pos * self.grid_size)
                current_load_items.append(self.canvas.create_line(px, 45, px, 100, arrow=tk.LAST, fill="#d9534f", width=3))
                current_load_items.append(self.canvas.create_text(px, 35, text=f"{val}kN", font=("Arial", 9, "bold"), fill="#d9534f"))
                current_load_items.append(self.canvas.create_text(px, 135, text=p_id, font=("Arial", 9, "bold"), fill="#555"))
                
                p_count = sum(1 for ld in span['loads'] if ld['type'] == "Point")
                offset_y = 150 + (p_count * 22)
                current_load_items.append(self.canvas.create_line(start_x, 105, start_x, offset_y+5, fill="gray60", dash=(2,2)))
                current_load_items.append(self.canvas.create_line(px, 105, px, offset_y+5, fill="gray60", dash=(2,2)))
                current_load_items.append(self.canvas.create_line(start_x, offset_y, px, offset_y, arrow=tk.BOTH, fill="#333"))
                current_load_items.append(self.canvas.create_text((start_x+px)/2, offset_y-8, text=f"{pos}m", font=("Arial", 8, "italic")))
                
                abs_pos = (px - self.supports[0]['x'])/self.grid_size
                self.p_load_coords.append({'x': abs_pos, 'label': p_id})
            elif l_type == "Moment":
                px = start_x + (pos * self.grid_size)
                current_load_items.append(self.canvas.create_arc(px-15, 85, px+15, 115, start=45, extent=270, style=tk.ARC, outline="purple", width=3))
                current_load_items.append(self.canvas.create_text(px, 70, text=f"{val}kNm", font=("Arial", 9, "bold"), fill="purple"))

            self.history_ids.append({'type': 'load', 'canvas_items': current_load_items, 'info': {'type': l_type}})

        except: pass

    def solve(self):
        if len(self.supports) < 2: return
        n = len(self.supports)
        A, B = np.zeros((n, n)), np.zeros(n)

        # Boundary Applied Moments Check
        start_moment = 0
        end_moment = 0
        for ld in self.spans[0]['loads']:
            if ld['type'] == "Moment" and ld['a'] == 0: start_moment = ld['v']
        if self.spans:
            for ld in self.spans[-1]['loads']:
                if ld['type'] == "Moment" and ld['a'] == self.spans[-1]['L']: end_moment = ld['v']

        for i in range(1, n-1):
            if self.supports[i]['type'] == "Hinge":
                A[i, i] = 1.0 # Moment at hinge is 0
                B[i] = 0
            else:
                L1, L2 = self.spans[i-1]['L'], self.spans[i]['L']
                A[i, i-1], A[i, i], A[i, i+1] = L1, 2*(L1+L2), L2
                B[i] = -6 * (self.calc_loading_term(i-1, "right") + self.calc_loading_term(i, "left"))
        
        # Left Support Boundary Condition
        if self.supports[0]['type'] == "Fixed":
            L = self.spans[0]['L']; A[0, 0], A[0, 1] = 2*L, L
            B[0] = -6 * self.calc_loading_term(0, "left")
        else: 
            A[0, 0] = 1.0
            B[0] = start_moment

        # Right Support Boundary Condition
        if self.supports[-1]['type'] == "Fixed":
            L = self.spans[-1]['L']; A[-1, -2], A[-1, -1] = L, 2*L
            B[-1] = -6 * self.calc_loading_term(-1, "right")
        else: 
            A[-1, -1] = 1.0
            B[-1] = end_moment

        try:
            m_sol = np.linalg.solve(A + np.eye(n)*1e-9, B)
            self.plot_results(m_sol)
        except: messagebox.showerror("Error", "Check your supports or hinge placement.")

    def calc_loading_term(self, idx, side):
        span = self.spans[idx]; L = span['L']; t = 0
        for ld in span['loads']:
            if ld['type'] == "UDL":
                w, a, d = ld['v'], ld['a'], ld['len']
                if side == "left": t += (w/(24*L)) * ((L-a)**4 - (L-(a+d))**4)
                else: t += (w/(24*L)) * ((a+d)**4 - a**4)
            elif ld['type'] == "Point":
                P, a = ld['v'], ld['a']; b = L - a
                t += (P*b*(L**2-b**2))/(6*L) if side=="left" else (P*a*(L**2-a**2))/(6*L)
            elif ld['type'] == "Moment":
                M, a = ld['v'], ld['a']
                if side == "left": t += (M / (6*L)) * (6*a*L - 3*a**2 - 2*L**2)
                else: t += (M / (6*L)) * (L**2 - 3*a**2)
        return t

    def plot_results(self, m_sol):
        tx, tv, tm = [], [], []
        curr_x = 0
        for i, span in enumerate(self.spans):
            L = span['L']; x_loc = np.linspace(0, L, 400)
            ms, vs = np.zeros_like(x_loc), np.zeros_like(x_loc)
            for ld in span['loads']:
                if ld['type'] == "UDL":
                    w, a, d = ld['v'], ld['a'], ld['len']
                    v_ld = np.where(x_loc < a, 0, np.where(x_loc <= a+d, w*(x_loc-a), w*d))
                    m_ld = np.where(x_loc < a, 0, np.where(x_loc <= a+d, 0.5*w*(x_loc-a)**2, w*d*(x_loc-(a+0.5*d))))
                    R2 = (w*d/L) * (a + 0.5*d); R1 = (w*d) - R2
                    vs += (R1 - v_ld); ms += (R1*x_loc - m_ld)
                elif ld['type'] == "Point":
                    P, a = ld['v'], ld['a']
                    vs += np.where(x_loc <= a, (P*(L-a))/L, -(P*a)/L)
                    ms += np.where(x_loc <= a, (P*(L-a)*x_loc)/L, (P*a*(L-x_loc))/L)
                elif ld['type'] == "Moment":
                    M, a = ld['v'], ld['a']
                    R1, R2 = -M/L, M/L
                    vs += R1
                    ms += np.where(x_loc <= a, R1*x_loc, R1*x_loc + M)
            
            v_final = vs + (m_sol[i+1]-m_sol[i])/L
            m_final = ms + (m_sol[i]*(1-x_loc/L) + m_sol[i+1]*(x_loc/L))
            tv.extend(v_final); tm.extend(m_final); tx.extend(x_loc + curr_x)
            curr_x += L

        tx_p = np.concatenate([[tx[0]], tx, [tx[-1]]])
        tv_p = np.concatenate([[0], tv, [0]])
        tm_p = np.concatenate([[0], tm, [0]])

        titles = ['Shear Force Diagram (kN)', 'Bending Moment Diagram (kNm)']
        for ax, data, color, title in zip([self.ax_shear, self.ax_moment], [tv_p, tm_p], ['#004085', '#a94442'], titles):
            ax.clear()
            ax.grid(True, which='major', linestyle='-', linewidth=0.8, color='#e0e0e0')
            ax.grid(True, which='minor', linestyle=':', linewidth=0.5, color='#f0f0f0', alpha=0.5)
            ax.minorticks_on()
            ax.plot(tx_p, data, color=color, lw=2.2)
            ax.fill_between(tx_p, 0, data, color=color, alpha=0.1)
            ax.axhline(0, color='black', lw=1.5)
            ax.set_title(title, weight='bold', size=11)
            
            ymax, ymin = np.max(data), np.min(data)
            range_y = max(abs(ymax), abs(ymin), 1)
            ax.set_ylim(ymin - 0.3*range_y, ymax + 0.3*range_y)

            pts = [{'x': s['pos_m'], 'l': s['label']} for s in self.supports] + self.p_load_coords
            for pt in pts:
                idx = np.abs(tx_p - pt['x']).argmin()
                val = data[idx]
                ax.text(pt['x'], val + (range_y*0.08 if val >= 0 else -range_y*0.12), 
                        f"{val:.2f}", ha='center', fontsize=8, weight='bold', color='black',
                        bbox=dict(facecolor='white', alpha=0.6, edgecolor='none', pad=1))

            diffs = np.diff(np.signbit(data).astype(int), prepend=0)
            crossings = np.where(diffs != 0)[0]
            split_pts = np.unique(np.concatenate([[0], crossings, [len(data)]]))
            for i in range(len(split_pts)-1):
                reg = np.arange(split_pts[i], split_pts[i+1])
                if len(reg) < 4: continue 
                mid = reg[len(reg)//2]
                val = data[mid]
                if abs(val) > (range_y * 0.015): 
                    sym = "+" if val > 0 else "-"
                    ax.text(tx_p[mid], val/2.2, sym, ha='center', va='center', 
                            bbox=dict(boxstyle="circle,pad=0.2", fc="white", ec=color, lw=1, alpha=0.9),
                            fontsize=9, weight='bold', color=color)

        self.fig.tight_layout()
        self.plot_canvas.draw()
        self.update_comprehensive_report(tx_p, tv_p, tm_p)

    def update_comprehensive_report(self, tx_p, tv_p, tm_p):
        self.report_box.config(state=tk.NORMAL); self.report_box.delete('1.0', tk.END)
        self.report_box.insert(tk.END, f"{'LOC/ID':<8} | {'SHEAR (kN)':<12} | {'MOMENT (kNm)':<12}\n" + "="*45 + "\n")
        all_pts = []
        for s in self.supports: all_pts.append({'x': s['pos_m'], 'l': s['label']})
        for p in self.p_load_coords: all_pts.append({'x': p['x'], 'l': p['label']})
        all_pts.sort(key=lambda x: x['x'])
        for pt in all_pts:
            idx = np.abs(tx_p - pt['x']).argmin()
            self.report_box.insert(tk.END, f"{pt['l']:<8} | {tv_p[idx]:<12.2f} | {tm_p[idx]:<12.2f}\n")
        self.report_box.config(state=tk.DISABLED)

    def reset(self):
        self.spans, self.supports, self.last_x, self.node_count, self.point_load_count, self.p_load_coords, self.history_ids = [], [], None, 0, 0, [], []
        self.canvas.delete("all"); self.draw_grid(); self.ax_shear.clear(); self.ax_moment.clear(); self.plot_canvas.draw()
        self.report_box.config(state=tk.NORMAL); self.report_box.delete('1.0', tk.END); self.report_box.config(state=tk.DISABLED)

if __name__ == "__main__":
    root = tk.Tk(); app = ProfessionalBeamApp(root); root.mainloop()