from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import matplotlib.pyplot as plt
from PIL import Image 
import customtkinter as ctk
from tkinter import messagebox
from DEPOSIT_New import run_quatrequ_config
import threading
import time

# -------------------- Pages --------------------
def show_figure_in_ctk(frame, fig):
    """Affiche une figure matplotlib dans un CTkFrame."""
    # On vide le frame
    for widget in frame.winfo_children():
        widget.destroy()

    canvas = FigureCanvasTkAgg(fig, master=frame)
    canvas.draw()
    canvas.get_tk_widget().pack(fill="both", expand=True)


def make_species_figure(tps, cs, sp_name, sp_index):
    """Crée une figure matplotlib (mode sombre) pour une espèce donnée."""
    plt.style.use("dark_background")

    fig, ax = plt.subplots(figsize=(8, 4))
    ax.plot(tps, cs[:, sp_index], label=sp_name, color="#A3672E", linewidth=2)  # couleur auto

    ax.set_xlabel("Temps")
    ax.set_ylabel("Concentration")
    ax.set_title(f"Évolution de l'espèce : {sp_name}")
    ax.grid(True, alpha=0.3)
    ax.legend()

    fig.tight_layout()
    return fig


class PlotWindow(ctk.CTkToplevel):
    def __init__(self, master, results):
        super().__init__(master)
        self.title("Courbes des espèces")
        self.geometry("900x600")

        self.tps = results["tps"]
        self.cs  = results["cs"]
        self.ind = results["ind"]

        # Récupération auto des espèces à partir de ind.i_XXX
        self.species = {
            name[2:].upper(): getattr(self.ind, name)
            for name in dir(self.ind)
            if name.startswith("i_")
        }

        # Bandeau haut (menu des espèces + bouton fermer)
        top = ctk.CTkFrame(self)
        top.pack(side="top", fill="x", padx=10, pady=10)

        self.plot_frame = ctk.CTkFrame(self)
        self.plot_frame.pack(side="top", fill="both", expand=True, padx=10, pady=(0, 10))

        self.var_espece = ctk.StringVar(value=list(self.species.keys())[0])
        self.menu_especes = ctk.CTkOptionMenu(top,variable=self.var_espece,values=list(self.species.keys()),command=self.update_plot)
        
        self.menu_especes.configure(button_color="#A3672E",button_hover_color="#AD7440",fg_color="#A3672E")
        self.menu_especes.pack(side="left", padx=5)

        btn_close = ctk.CTkButton(top, text="Fermer", command=self.destroy,fg_color="#A3672E", hover_color="#963232")
        btn_close.pack(side="right", padx=5)

        # Premier plot
        self.update_plot(self.var_espece.get())

    def update_plot(self, sp_name):
        idx = self.species[sp_name]
        fig = make_species_figure(self.tps, self.cs, sp_name, idx)
        show_figure_in_ctk(self.plot_frame, fig)
        
class ConditionsPage(ctk.CTkFrame):
    def __init__(self, master):
        super().__init__(master)

        # Titre
        ctk.CTkLabel(self, text="Conditions opératoires", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=3, padx=20, pady=10, sticky="nw"   # FIX: 'nw' au lieu de 'wn'
        )
        self.grid_columnconfigure(2, weight=1, minsize=200)
        
        img = ctk.CTkImage(
        light_image=Image.open("Images/logo_onera_light.png"),
        dark_image=Image.open("Images/logo_onera_dark.png"),
        size=(200, 46)  # ajuste taille ici
        )

        self.logo_label = ctk.CTkLabel(self, image=img, text="")
        self.logo_label.grid(row=0,column=2, padx=10, pady=10,sticky= "e")

        # Entrées
        ctk.CTkLabel(self, text="Température (°C) :").grid(row=1, column=0, padx=20, pady=8, sticky="e")
        ctk.CTkLabel(self, text="Pression (Pa) :").grid(      row=2, column=0, padx=20, pady=8, sticky="e")

        self.entry_T = ctk.CTkEntry(self, width=160)
        self.entry_P = ctk.CTkEntry(self, width=160)
        self.entry_T.insert(0, "160.0")
        self.entry_P.insert(0, "1031000.0")
        self.entry_T.grid(row=1, column=1, padx=10, pady=8, sticky="w")
        self.entry_P.grid(row=2, column=1, padx=10, pady=8, sticky="w")

        # Aide
        ctk.CTkLabel(self, text="Les valeurs par défaut sont nominales",
                     text_color="#935D2B").grid(row=3, column=0, columnspan=2, padx=20, pady=(6, 0), sticky="w")

        self.grid_columnconfigure(0, weight=0)
        self.grid_columnconfigure(1, weight=1)


class SolveurPage(ctk.CTkFrame):
    def __init__(self, master, get_conditions_callable, show_plots_callable):
        super().__init__(master)
        self.get_conditions = get_conditions_callable
        self.show_plots = show_plots_callable
        self.stop_requested = False
        ctk.CTkLabel(self, text="Paramètres solveur", font=("Segoe UI", 18, "bold")).grid(
            row=0, column=0, columnspan=3, padx=20, pady=10, sticky="w"
        )
        self.grid_columnconfigure(2, weight=1, minsize=200)
        
        img = ctk.CTkImage(
        light_image=Image.open("Images/logo_onera_light.png"),
        dark_image=Image.open("Images/logo_onera_dark.png"),
        size=(200, 46)  # ajuste taille ici
        )

        self.logo_label = ctk.CTkLabel(self, image=img, text="")
        self.logo_label.grid(row=0,column=2, padx=10, pady=10,sticky= "e")

        # krep
        ctk.CTkLabel(self, text="Reprise de la simulation :").grid(row=1, column=0, padx=20, pady=8, sticky="e")
        self.krep_var = ctk.IntVar(value=0)
        self.krep_sw  = ctk.CTkSwitch(self, text="", variable=self.krep_var,
                                      onvalue=1, offvalue=0, progress_color="#A3672E")
        self.krep_sw.grid(row=1, column=1, padx=20, pady=8, sticky="w")

        # dt / durée / niter / nimod
        labels = [
            ("Pas de temps (s) :", 2),
            ("Durée de la simulation (s) :", 3),
            ("Nombre d'itérations (opt.) :", 4),
            ("Pas avant sauvegarde (nimod) :", 5)
        ]

        for text, row in labels:
            ctk.CTkLabel(self, text=text).grid(row=row, column=0, padx=20, pady=8, sticky="e")

        self.entry_dt    = ctk.CTkEntry(self, width=140)
        self.entry_duree = ctk.CTkEntry(self, width=140)
        self.entry_niter = ctk.CTkEntry(self, width=140)
        self.entry_nimod = ctk.CTkEntry(self, width=140)

        self.entry_dt.insert(0, "0.01")
        self.entry_duree.insert(0, "10")
        self.entry_niter.insert(0, "")
        self.entry_nimod.insert(0, "")

        self.entry_dt.grid(    row=2, column=1, padx=20, pady=8, sticky="w")
        self.entry_duree.grid( row=3, column=1, padx=20, pady=8, sticky="w")
        self.entry_niter.grid( row=4, column=1, padx=20, pady=8, sticky="w")
        self.entry_nimod.grid( row=5, column=1, padx=20, pady=8, sticky="w")

        # Auto buttons
        ctk.CTkButton(self, text="Auto", fg_color="#A3672E",
                      command=self._auto_niter, width=110).grid(row=4, column=2, pady=8)
        ctk.CTkButton(self, text="Auto", fg_color="#A3672E",
                      command=self._auto_nimod, width=110).grid(row=5, column=2, pady=8)

        # RENDERING: ligne extensible
        self.grid_rowconfigure(7, weight=1)
        
        # --- Barre de progression (invisible au départ)
        self.progress = ctk.CTkProgressBar(self, width=400, height=12)
        self.progress.grid(row=8, column=0, columnspan=3, padx=10, pady=(5, 5), sticky="w")
        self.progress.set(0)
        self.progress.grid_remove()     # <<< cachée au démarrage
        
        # --- Label d'itération (invisible aussi)
        self.iter_label = ctk.CTkLabel(self, text="", text_color="orange")
        self.iter_label.grid(row=7, column=0, columnspan=3, padx=10, pady=(0, 0), sticky="w")
        self.iter_label.grid_remove()
        
        # Bouton Run
        # --- Bouton lancer
        self.btn_run = ctk.CTkButton(
            self, text="Lancer la simulation", fg_color="#A3672E",
            hover_color="#30A32E", command=self._run
        )
        self.btn_run.grid(row=9, column=0, padx=10, pady=10, sticky="w")
                          
        # --- Bouton arrêter (désactivé au départ)
        self.btn_stop = ctk.CTkButton(
            self, text="Arrêter", fg_color="#8A1E1E",
            hover_color="#C53131", command=self._stop, state="disabled"
        )
        self.btn_stop.grid(row=9, column=1, padx=10, pady=10, sticky="w")
        self.btn_stop.grid_remove()
        
    # ----------- Auto Fill ----------
    def _auto_niter(self):
        try:
            dt    = float(self.entry_dt.get())
            duree = float(self.entry_duree.get())
            niter = max(1, int(duree / dt))
            self.entry_niter.delete(0, "end")
            self.entry_niter.insert(0, str(niter))
        except:
            pass

    def _auto_nimod(self):
        try:
            dt    = float(self.entry_dt.get())
            duree = float(self.entry_duree.get())
            niter = max(1, int(duree / dt))
            nm    = max(1, niter // 100)
            self.entry_nimod.delete(0, "end")
            self.entry_nimod.insert(0, str(nm))
        except:
            pass
    def _stop(self):
        self.stop_requested = True
        self.iter_label.configure(text="Arrêt demandé...")

    # ----------- LANCEMENT SIMU ----------
    def _run(self):
        def task():
            try:
                self.stop_requested = False
    
                # UI : activer Stop, désactiver Run
                self.btn_run.configure(state="disabled")
                self.btn_stop.configure(state="normal")
                self.btn_stop.grid()      
    
                # Afficher progress bar + label
                self.progress.grid()
                self.iter_label.grid()
                self.progress.set(0)
                self.iter_label.configure(text="Démarrage...")
    
                # --- Récup paramètres ---
                krep  = int(self.krep_var.get())
                dt    = float(self.entry_dt.get())
                duree = float(self.entry_duree.get())
                raw_n = self.entry_niter.get().strip()
                raw_m = self.entry_nimod.get().strip()
                niter_override = int(raw_n) if raw_n else None
                nimod          = int(raw_m) if raw_m else None
                TpetroOXY, PpetroOXY = self.get_conditions()
    
                # --- Callback progression ---
                def on_progress(it, niter):
                    if self.stop_requested:
                        raise KeyboardInterrupt
                    if it % 20 == 0 or it == niter-1:
                        self.progress.set(it / niter)
                        self.iter_label.configure(text=f"Itération : {it} / {niter}")
                        self.update_idletasks()
    
                # --- Simulation ---
                results = run_quatrequ_config(
                    dt=dt, duree=duree, krep=krep,
                    niter_override=niter_override,
                    nimod=nimod,
                    TpetroOXY=TpetroOXY,
                    PpetroOXY=PpetroOXY,
                    progress_callback=on_progress
                )
    
                if not self.stop_requested:
                    self.show_plots(results)
                    messagebox.showinfo("OK", "Simulation terminée.")
    
            except KeyboardInterrupt:
                messagebox.showinfo("Info", "Simulation arrêtée par l’utilisateur.")
    
            except Exception as e:
                messagebox.showerror("Erreur", str(e))
    
            finally:
                # Nettoyage UI
                self.btn_run.configure(state="normal")
                self.btn_stop.configure(state="disabled")
                self.btn_stop.grid_remove() 
                self.progress.grid_remove()
                self.iter_label.grid_remove()
                self.stop_requested = False
    
        threading.Thread(target=task, daemon=True).start()



# -------------------- App (menu latéral + pages) --------------------

class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        ctk.set_appearance_mode("system")
        ctk.set_default_color_theme("dark-blue")  # "blue", "dark-blue", "green"

        self.title("DEPOSIT – QUATREQU")
        self.geometry("900x506")

        # Grille principale : menu à gauche, page à droite
        self.grid_columnconfigure(0, weight=0)  # sidebar
        self.grid_columnconfigure(1, weight=1)  # content
        self.grid_rowconfigure(0, weight=1)

        # Sidebar (menu)
        self.sidebar = ctk.CTkFrame(self, border_color="#A3672E", border_width=3)
        self.sidebar.grid(row=0, column=0, sticky="nsw", padx=15, pady=15)
        self.sidebar.grid_propagate(False)
        self.sidebar.configure(width=230)

        ctk.CTkLabel(self.sidebar, text="Menu", font=("Segoe UI", 18, "bold")).pack(padx=16, pady=(18, 8), anchor="w")

        # Bouton Quitter
        self.btn_quit = ctk.CTkButton(self.sidebar, text="Quitter", command=self._quit,
                                      fg_color="#A3672E", hover_color="#963232")
        self.btn_quit.pack(padx=16, pady=12, fill="x", side="bottom")

        # Boutons de sélection de page
        self.btn_cond = ctk.CTkButton(self.sidebar, text="Conditions", border_color="#A3672E", border_width=2,
                                      command=lambda: self.show_page("conditions"))
        self.btn_solv = ctk.CTkButton(self.sidebar, text="Solveur",    border_color="#A3672E", border_width=2,
                                      command=lambda: self.show_page("solveur"))
        self.btn_cond.pack(padx=8, pady=8, fill="x")
        self.btn_solv.pack(padx=8, pady=8, fill="x")

        # Contenu (stack de pages)
        self.content = ctk.CTkFrame(self, corner_radius=0)
        self.content.grid(row=0, column=1, sticky="nsew", padx=(6, 6), pady=(6, 6))
        self.content.grid_rowconfigure(0, weight=1)
        self.content.grid_columnconfigure(0, weight=1)

        # Pages
        self.page_conditions = ConditionsPage(self.content)
        self.page_solveur    = SolveurPage(
            self.content,get_conditions_callable=self._read_conditions,show_plots_callable=self._show_plots,)

        # Dictionnaire des pages
        self.pages = {
            "conditions": self.page_conditions,
            "solveur":    self.page_solveur,
        }
        # placer et masquer au départ
        for p in self.pages.values():
            p.grid(row=0, column=0, sticky="nsew", padx=30, pady=30)
            p.grid_remove()

        # Couleurs actives/inactives (optionnel)
        self._btn_active_fg    = ("#A3672E", "gray20")
        self._btn_active_hover = ("gray35", "gray28")
        self._btn_inactive_fg  = ("#A3672E", "#A3672E")
        self._btn_inactive_hover = ("#AD7440", "#AD7440")

        self.show_page("conditions")

    def _quit(self):
        self.destroy()

    def _read_conditions(self):
        """Récupère T et P depuis la page Conditions en float sécurisé."""
        try:
            T = float(self.page_conditions.entry_T.get())
        except:
            T = 160.0  # fallback
        try:
            P = float(self.page_conditions.entry_P.get())
        except:
            P = 1.031e6
        return T, P

    def show_page(self, name: str):
        # Masquer toutes les pages
        for p in self.pages.values():
            p.grid_remove()
        # Afficher la page demandée
        self.pages[name].grid(row=0, column=0, sticky="nsew", padx=30, pady=30)

        # Mise à jour des couleurs des boutons (optionnel)
        if name == "conditions":
            self.btn_cond.configure(fg_color=self._btn_active_fg,   hover_color=self._btn_active_hover,   text_color="grey")
            self.btn_solv.configure(fg_color=self._btn_inactive_fg, hover_color=self._btn_inactive_hover, text_color="white")
        else:
            self.btn_solv.configure(fg_color=self._btn_active_fg,   hover_color=self._btn_active_hover,   text_color="grey")
            self.btn_cond.configure(fg_color=self._btn_inactive_fg, hover_color=self._btn_inactive_hover, text_color="white")

    def _show_plots(self, results):
        if not results:
            messagebox.showwarning("Plots", "Pas de résultats de simulation à afficher.")
            return
        PlotWindow(self, results)

# -------------------- Main --------------------
if __name__ == "__main__":
    app = App()
    app.mainloop()
