import json
import os
import re
import ssl
import threading
import urllib.error
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from kivy.app import App
from kivy.clock import Clock
from kivy.core.window import Window
from kivy.graphics import Color, Line, RoundedRectangle
from kivy.uix.behaviors import ButtonBehavior
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.floatlayout import FloatLayout
from kivy.uix.gridlayout import GridLayout
from kivy.uix.label import Label
from kivy.uix.scrollview import ScrollView
from kivy.uix.textinput import TextInput
from kivy.uix.video import Video
from kivy.utils import platform

# Palette Dark IA (Obsidienne + Cyan électrique + Violet néon)
Window.clearcolor = (0.04, 0.05, 0.09, 1)

BASE_PAYS = "https://" + "iptv-org.github.io" + "/iptv/countries/"
PAYS_SOURCES = [
    ("Tunisie", "tn.m3u"),
    ("France", "fr.m3u"),
    ("Algérie", "dz.m3u"),
    ("Maroc", "ma.m3u"),
    ("Égypte", "eg.m3u"),
    ("Émirats (UAE)", "ae.m3u"),
    ("Arabie Saoudite", "sa.m3u"),
    ("Qatar", "qa.m3u"),
    ("Liban", "lb.m3u"),
    ("Jordanie", "jo.m3u"),
    ("Koweït", "kw.m3u"),
    ("Irak", "iq.m3u"),
    ("Belgique", "be.m3u"),
    ("Suisse", "ch.m3u"),
    ("Canada", "ca.m3u"),
]

FICHIER_CACHE_JSON = "cache_chaines_pays.json"
PROXY_URL = ""
USER_AGENT = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
    "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
)


class BoutonIA(ButtonBehavior, BoxLayout):
    """Bouton moderne avec fond arrondi et contour néon subtil."""

    def __init__(
        self,
        texte="",
        couleur_fond=(0.10, 0.12, 0.19, 1),
        couleur_bord=(0.20, 0.78, 0.98, 0.35),
        couleur_texte=(0.95, 0.97, 1, 1),
        taille_police="13sp",
        rayon=14,
        **kwargs,
    ):
        super().__init__(**kwargs)
        self.orientation = "vertical"
        self.padding = [10, 6, 10, 6]
        self._couleur_fond = couleur_fond
        self._couleur_bord = couleur_bord
        self._rayon = rayon

        with self.canvas.before:
            self.c_bg = Color(*couleur_fond)
            self.rect_bg = RoundedRectangle(
                pos=self.pos, size=self.size, radius=[self._rayon]
            )
            self.c_line = Color(*couleur_bord)
            self.line_bg = Line(
                rounded_rectangle=(
                    self.x,
                    self.y,
                    self.width,
                    self.height,
                    self._rayon,
                ),
                width=1.1,
            )

        self.bind(pos=self._maj_forme, size=self._maj_forme)
        self.lbl = Label(
            text=texte,
            markup=True,
            halign="center",
            valign="middle",
            color=couleur_texte,
            font_size=taille_police,
        )
        self.lbl.bind(size=self._maj_texte)
        self.add_widget(self.lbl)

    def _maj_texte(self, instance, val):
        instance.text_size = (val[0] - 8, val[1])

    def _maj_forme(self, *args):
        self.rect_bg.pos = self.pos
        self.rect_bg.size = self.size
        self.line_bg.rounded_rectangle = (
            self.x,
            self.y,
            self.width,
            self.height,
            self._rayon,
        )

    def changer_style(self, couleur_fond, couleur_bord=None):
        self.c_bg.rgba = couleur_fond
        if couleur_bord:
            self.c_line.rgba = couleur_bord


class ConteneurVideoCliquable(ButtonBehavior, FloatLayout):
    """Zone vidéo : un clic bascule immédiatement en plein écran."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            Color(0.06, 0.08, 0.13, 1)
            self.bg = RoundedRectangle(pos=self.pos, size=self.size, radius=[16])
            Color(0.22, 0.78, 1.0, 0.45)
            self.bord = Line(
                rounded_rectangle=(self.x, self.y, self.width, self.height, 16),
                width=1.2,
            )
        self.bind(pos=self._maj, size=self._maj)

    def _maj(self, *args):
        self.bg.pos = self.pos
        self.bg.size = self.size
        self.bord.rounded_rectangle = (self.x, self.y, self.width, self.height, 16)
class TVLiveApp(App):
    def build(self):
        self.title = "NOVA AI TV"
        self.chaines = []
        self.pays_actif = "Tous"
        self.filtre_actives_seulement = False
        self.url_actuelle = ""
        self.nom_chaine_actuelle = ""
        self.video_player = None
        self.tentative_id = 0
        self.est_plein_ecran = False

        # Calque racine permettant d'afficher le plein écran par-dessus l'interface
        self.ecran_racine = FloatLayout()

        # Interface principale
        self.root_layout = BoxLayout(orientation="vertical", padding=12, spacing=10)

        # 1. En-tête IA (Logo + Badge AI + Actions)
        header = BoxLayout(size_hint_y=0.075, spacing=8)
        titre = Label(
            text="[b][color=38bdf8]NOVA[/color] [color=c084fc]AI[/color] [color=f8fafc]TV[/color][/b]\n[size=10sp][color=64748b]SMART LIVE ENGINE[/color][/size]",
            markup=True,
            font_size="18sp",
            size_hint_x=0.40,
            halign="left",
            valign="middle",
        )
        titre.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        self.btn_scan = BoutonIA(
            texte="[b]Scan IA Actives[/b]",
            couleur_fond=(0.14, 0.18, 0.34, 1),
            couleur_bord=(0.65, 0.45, 0.98, 0.7),
            taille_police="12sp",
            size_hint_x=0.31,
        )
        self.btn_scan.bind(on_release=lambda x: self.lancer_scan_region())

        btn_refresh = BoutonIA(
            texte="[b]Sync M3U[/b]",
            couleur_fond=(0.08, 0.24, 0.26, 1),
            couleur_bord=(0.20, 0.85, 0.75, 0.7),
            taille_police="12sp",
            size_hint_x=0.29,
        )
        btn_refresh.bind(on_release=lambda x: self.lancer_telechargement_m3u())

        header.add_widget(titre)
        header.add_widget(self.btn_scan)
        header.add_widget(btn_refresh)
        self.root_layout.add_widget(header)

        # 2. Lecteur Vidéo Cliquable (Clic = Plein Écran immédiat)
        self.video_container = ConteneurVideoCliquable(size_hint_y=0.38)
        self.video_container.bind(on_release=self.basculer_plein_ecran)

        self.placeholder_video = Label(
            text="[b][color=38bdf8]● PRÊT POUR LE DIRECT[/color][/b]\n[size=12sp][color=94a3b8]Sélectionnez une chaîne • Cliquez sur l'écran pour le Plein Écran[/color][/size]",
            markup=True,
            halign="center",
            pos_hint={"center_x": 0.5, "center_y": 0.5},
        )
        self.video_container.add_widget(self.placeholder_video)
        self.root_layout.add_widget(self.video_container)

        # 3. Barre de statut + Boutons Plein Écran & VLC
        control_bar = BoxLayout(size_hint_y=0.06, spacing=8)
        self.lbl_status = Label(
            text="Initialisation des flux par pays...",
            font_size="12sp",
            color=(0.82, 0.88, 0.96, 1),
            halign="left",
            valign="middle",
        )
        self.lbl_status.bind(size=lambda inst, val: setattr(inst, "text_size", val))

        btn_fs = BoutonIA(
            texte="[b]Plein Écran[/b]",
            couleur_fond=(0.12, 0.25, 0.38, 1),
            couleur_bord=(0.22, 0.78, 1.0, 0.8),
            taille_police="11sp",
            size_hint_x=0.26,
        )
        btn_fs.bind(on_release=self.basculer_plein_ecran)

        btn_vlc = BoutonIA(
            texte="[b]VLC[/b]",
            couleur_fond=(0.28, 0.15, 0.10, 1),
            couleur_bord=(0.98, 0.55, 0.20, 0.7),
            taille_police="11sp",
            size_hint_x=0.18,
        )
        btn_vlc.bind(on_release=self.ouvrir_lecteur_externe)

        control_bar.add_widget(self.lbl_status)
        control_bar.add_widget(btn_fs)
        control_bar.add_widget(btn_vlc)
        self.root_layout.add_widget(control_bar)

        # 4. Barre de recherche IA stylisée
        search_wrapper = BoxLayout(size_hint_y=0.06, padding=[2, 0, 2, 0])
        self.input_recherche = TextInput(
            hint_text="Rechercher une chaîne (Watania, Nessma, TF1, MBC...)",
            multiline=False,
            font_size="13sp",
            padding=[12, 10, 12, 10],
            background_normal="",
            background_color=(0.09, 0.11, 0.18, 1),
            foreground_color=(0.95, 0.98, 1, 1),
            hint_text_color=(0.45, 0.52, 0.65, 1),
            cursor_color=(0.22, 0.78, 1.0, 1),
        )
        self.input_recherche.bind(text=self.on_recherche)
        search_wrapper.add_widget(self.input_recherche)
        self.root_layout.add_widget(search_wrapper)

        # 5. Barre horizontale des PAYS (Pilules modernes)
        self.scroll_pays = ScrollView(
            size_hint_y=0.058, do_scroll_y=False, do_scroll_x=True
        )
        self.box_pays = BoxLayout(
            orientation="horizontal", spacing=8, size_hint_x=None
        )
        self.box_pays.bind(minimum_width=self.box_pays.setter("width"))
        self.scroll_pays.add_widget(self.box_pays)
        self.root_layout.add_widget(self.scroll_pays)

        # 6. Grille des cartes chaînes
        self.scroll_chaines = ScrollView(size_hint_y=0.367)
        self.grid_chaines = GridLayout(
            cols=2, spacing=10, size_hint_y=None, padding=[2, 4, 2, 8]
        )
        self.grid_chaines.bind(minimum_height=self.grid_chaines.setter("height"))
        self.scroll_chaines.add_widget(self.grid_chaines)
        self.root_layout.add_widget(self.scroll_chaines)

        self.ecran_racine.add_widget(self.root_layout)

        # Calque Plein Écran (masqué par défaut)
        self.calque_plein_ecran = FloatLayout()
        self.zone_video_fs = ConteneurVideoCliquable(
            size_hint=(1, 1), pos_hint={"x": 0, "y": 0}
        )
        self.zone_video_fs.bind(on_release=self.basculer_plein_ecran)

        self.btn_quitter_fs = BoutonIA(
            texte="[b]✕ Quitter Plein Écran[/b]",
            couleur_fond=(0.06, 0.08, 0.14, 0.85),
            couleur_bord=(0.22, 0.78, 1.0, 0.9),
            taille_police="12sp",
            size_hint=(None, None),
            size=("175dp", "38dp"),
            pos_hint={"right": 0.98, "top": 0.97},
        )
        self.btn_quitter_fs.bind(on_release=self.basculer_plein_ecran)

        self.generer_boutons_pays()
        self.lancer_telechargement_m3u()
        return self.ecran_racine

    def basculer_plein_ecran(self, *args):
        if self.video_player is None:
            return

        if not self.est_plein_ecran:
            # Passer en plein écran
            self.est_plein_ecran = True
            self.video_container.remove_widget(self.video_player)
            self.zone_video_fs.clear_widgets()
            self.zone_video_fs.add_widget(self.video_player)
            self.calque_plein_ecran.clear_widgets()
            self.calque_plein_ecran.add_widget(self.zone_video_fs)
            self.calque_plein_ecran.add_widget(self.btn_quitter_fs)
            self.ecran_racine.add_widget(self.calque_plein_ecran)
            self._orienter_ecran_android(paysage=True)
        else:
            # Revenir à l'affichage normal
            self.est_plein_ecran = False
            self.zone_video_fs.remove_widget(self.video_player)
            self.ecran_racine.remove_widget(self.calque_plein_ecran)
            self.video_container.clear_widgets()
            self.video_container.add_widget(self.video_player)
            self._orienter_ecran_android(paysage=False)

    def _orienter_ecran_android(self, paysage=True):
        if platform == "android":
            try:
                from jnius import autoclass

                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                ActivityInfo = autoclass("android.content.pm.ActivityInfo")
                mode = (
                    ActivityInfo.SCREEN_ORIENTATION_SENSOR_LANDSCAPE
                    if paysage
                    else ActivityInfo.SCREEN_ORIENTATION_PORTRAIT
                )
                PythonActivity.mActivity.setRequestedOrientation(mode)
            except Exception:
                pass

    def _creer_opener(self):
        ctx = ssl.create_default_context()
        ctx.check_hostname = False
        ctx.verify_mode = ssl.CERT_NONE
        handlers = [urllib.request.HTTPSHandler(context=ctx)]
        if PROXY_URL:
            handlers.append(
                urllib.request.ProxyHandler({"http": PROXY_URL, "https": PROXY_URL})
            )
        return urllib.request.build_opener(*handlers)

    def _construire_headers(self, url, referer_m3u=""):
        origine = "/".join(url.split("/")[:3]) + "/"
        return {
            "User-Agent": USER_AGENT,
            "Referer": referer_m3u if referer_m3u else origine,
            "Origin": origine.rstrip("/"),
            "Accept": "*/*",
        }

    def _telecharger_un_pays(self, item_pays):
        nom_pays, fichier_m3u = item_pays
        opener = self._creer_opener()
        url = BASE_PAYS + fichier_m3u
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with opener.open(req, timeout=10) as response:
                contenu = response.read().decode("utf-8", errors="ignore")
            return self.parser_m3u(contenu, nom_pays)
        except Exception:
            return []

    def lancer_telechargement_m3u(self):
        self.filtre_actives_seulement = False
        self.btn_scan.lbl.text = "[b]Scan IA Actives[/b]"
        self.lbl_status.text = "Synchronisation des flux satellites & IPTV..."
        threading.Thread(target=self._telecharger_et_parser, daemon=True).start()

    def _telecharger_et_parser(self):
        toutes_chaines = []
        with ThreadPoolExecutor(max_workers=10) as pool:
            resultats_par_pays = list(pool.map(self._telecharger_un_pays, PAYS_SOURCES))

        for liste_pays in resultats_par_pays:
            toutes_chaines.extend(liste_pays)

        if toutes_chaines:
            try:
                with open(FICHIER_CACHE_JSON, "w", encoding="utf-8") as f:
                    json.dump(toutes_chaines, f, ensure_ascii=False)
            except Exception:
                pass
        elif os.path.exists(FICHIER_CACHE_JSON):
            try:
                with open(FICHIER_CACHE_JSON, "r", encoding="utf-8") as f:
                    toutes_chaines = json.load(f)
            except Exception:
                pass

        Clock.schedule_once(lambda dt: self._maj_interface(toutes_chaines), 0)

    def parser_m3u(self, texte, nom_pays):
        if "#EXTINF" not in texte:
            return []

        liste = []
        lignes = texte.splitlines()
        nom_courant = "Chaîne inconnue"
        groupe_courant = "Général"
        referer_courant = ""

        for ligne in lignes:
            ligne = ligne.strip()
            if not ligne:
                continue
            if ligne.startswith("#EXTINF:"):
                match_groupe = re.search(r'group-title="([^"]*)"', ligne)
                groupe_courant = (
                    match_groupe.group(1).strip()
                    if match_groupe and match_groupe.group(1).strip()
                    else "Général"
                )
                match_ref = re.search(r'http-referrer="([^"]*)"', ligne)
                if match_ref:
                    referer_courant = match_ref.group(1).strip()
                if "," in ligne:
                    nom_courant = ligne.split(",")[-1].strip()
            elif ligne.startswith("#EXTVLCOPT:http-referrer="):
                referer_courant = ligne.split("=", 1)[1].strip()
            elif not ligne.startswith("#") and ligne.startswith("http"):
                if "[Geo-blocked]" not in nom_courant:
                    liste.append(
                        {
                            "nom": nom_courant,
                            "pays": nom_pays,
                            "categorie": groupe_courant,
                            "url": ligne,
                            "referer": referer_courant,
                            "statut": None,
                        }
                    )
                nom_courant = "Chaîne inconnue"
                groupe_courant = "Général"
                referer_courant = ""
        return liste

    def _maj_interface(self, chaines_parsees):
        self.chaines = chaines_parsees
        if not self.chaines:
            self.lbl_status.text = "Erreur réseau : vérifiez votre connexion"
            return

        self.lbl_status.text = f"{len(self.chaines)} chaînes • {len(PAYS_SOURCES)} pays disponibles"
        self.generer_boutons_pays()
        self.appliquer_filtres()

    def generer_boutons_pays(self):
        self.box_pays.clear_widgets()
        noms_pays = ["Tous"] + [p[0] for p in PAYS_SOURCES]

        for pays in noms_pays:
            est_actif = pays == self.pays_actif
            btn = BoutonIA(
                texte=f"[b]{pays}[/b]" if est_actif else pays,
                couleur_fond=(0.14, 0.34, 0.56, 1) if est_actif else (0.09, 0.11, 0.17, 1),
                couleur_bord=(0.22, 0.82, 1.0, 0.95) if est_actif else (0.25, 0.30, 0.42, 0.4),
                taille_police="12sp",
                rayon=16,
                size_hint_x=None,
                width=max(84, len(pays) * 11),
            )
            btn.bind(on_release=lambda instance, p=pays: self.choisir_pays(p))
            self.box_pays.add_widget(btn)

    def choisir_pays(self, pays):
        self.pays_actif = pays
        self.generer_boutons_pays()
        self.appliquer_filtres()

    def on_recherche(self, instance, texte):
        self.appliquer_filtres()

    def _filtrer_liste_courante(self):
        mot_cle = self.input_recherche.text.strip().lower()
        resultats = []

        for ch in self.chaines:
            ok_pays = self.pays_actif == "Tous" or ch["pays"] == self.pays_actif
            ok_recherche = (
                not mot_cle
                or mot_cle in ch["nom"].lower()
                or mot_cle in ch["pays"].lower()
            )
            ok_active = (
                not self.filtre_actives_seulement or ch.get("statut") is True
            )

            if ok_pays and ok_recherche and ok_active:
                resultats.append(ch)
        return resultats

    def appliquer_filtres(self):
        resultats = self._filtrer_liste_courante()
        # Limiter à 36 cartes simultanées pour une fluidité parfaite sur PC et Android
        self.afficher_chaines(resultats[:36])

    def lancer_scan_region(self):
        if self.filtre_actives_seulement:
            self.filtre_actives_seulement = False
            self.btn_scan.lbl.text = "[b]Scan IA Actives[/b]"
            self.lbl_status.text = f"Pays : {self.pays_actif} (toutes)"
            self.appliquer_filtres()
            return

        # Scanner uniquement les 36 chaînes affichées pour éviter toute surcharge réseau/CPU
        cibles = self._filtrer_liste_courante()[:36]
        if not cibles:
            return

        self.lbl_status.text = f"Analyse IA des flux ({self.pays_actif})..."
        self.btn_scan.disabled = True
        threading.Thread(
            target=self._executer_scan_region, args=(cibles,), daemon=True
        ).start()

    def _tester_flux_unique(self, ch):
        opener = self._creer_opener()
        headers = self._construire_headers(ch["url"], ch.get("referer", ""))
        try:
            req = urllib.request.Request(ch["url"], headers=headers)
            with opener.open(req, timeout=2.5) as resp:
                return resp.status == 200
        except Exception:
            return False

    def _executer_scan_region(self, cibles):
        # 8 workers max pour ne pas saturer le CPU ni le routeur
        with ThreadPoolExecutor(max_workers=8) as pool:
            statuts = list(pool.map(self._tester_flux_unique, cibles))

        actives = sum(1 for s in statuts if s)
        Clock.schedule_once(
            lambda dt: self._fin_scan_region(cibles, statuts, actives), 0
        )

    def _fin_scan_region(self, cibles, statuts, actives):
        for ch, ok in zip(cibles, statuts):
            ch["statut"] = ok

        self.btn_scan.disabled = False
        self.filtre_actives_seulement = True
        self.btn_scan.lbl.text = "[b]Tout afficher[/b]"
        self.lbl_status.text = f"{actives} flux actifs détectés ({self.pays_actif})"
        self.appliquer_filtres()

    def afficher_chaines(self, liste):
        self.grid_chaines.clear_widgets()
        for ch in liste:
            bg = (0.08, 0.10, 0.16, 1)
            bord = (0.22, 0.78, 1.0, 0.25)
            puce = "[color=38bdf8]●[/color]"

            if ch.get("statut") is True:
                bg = (0.07, 0.20, 0.16, 1)
                bord = (0.16, 0.85, 0.55, 0.75)
                puce = "[color=34d399]●[/color]"
            elif ch.get("statut") is False:
                bg = (0.20, 0.08, 0.11, 1)
                bord = (0.95, 0.30, 0.38, 0.65)
                puce = "[color=f87171]●[/color]"

            btn = BoutonIA(
                texte=f"{puce} [b]{ch['nom']}[/b]\n[size=11sp][color=7dd3fc]{ch['pays']}[/color] [color=64748b]• {ch['categorie']}[/color][/size]",
                couleur_fond=bg,
                couleur_bord=bord,
                taille_police="13sp",
                rayon=14,
                size_hint_y=None,
                height="74dp",
            )
            btn.bind(
                on_release=lambda instance, c=ch, b=btn: self.lancer_chaine(c, b)
            )
            self.grid_chaines.add_widget(btn)

    def _liberer_lecteur_proprement(self):
        if self.video_player is not None:
            ancien = self.video_player
            self.video_player = None
            try:
                ancien.volume = 0
                ancien.state = "stop"
            except Exception:
                pass
            threading.Thread(
                target=self._unload_en_fond, args=(ancien,), daemon=True
            ).start()

    def _unload_en_fond(self, lecteur):
        try:
            lecteur.unload()
        except Exception:
            pass

    def lancer_chaine(self, chaine, bouton_clique):
        self.url_actuelle = chaine["url"]
        self.nom_chaine_actuelle = chaine["nom"]
        self.tentative_id += 1
        id_courant = self.tentative_id

        if self.est_plein_ecran:
            self.basculer_plein_ecran()

        self._liberer_lecteur_proprement()

        self.video_container.clear_widgets()
        self.video_container.add_widget(
            Label(
                text=f"[b][color=38bdf8]CONNEXION AU FLUX...[/color][/b]\n[size=13sp]{chaine['nom']} ({chaine['pays']})[/size]",
                markup=True,
                halign="center",
                pos_hint={"center_x": 0.5, "center_y": 0.5},
            )
        )
        self.lbl_status.text = f"Vérification : {chaine['nom']}..."

        threading.Thread(
            target=self._verifier_et_lire,
            args=(chaine, bouton_clique, id_courant),
            daemon=True,
        ).start()

    def _verifier_et_lire(self, chaine, bouton_clique, id_courant):
        opener = self._creer_opener()
        headers = self._construire_headers(
            chaine["url"], chaine.get("referer", "")
        )
        statut_ok = False
        raison = "Flux inaccessible"

        try:
            req = urllib.request.Request(chaine["url"], headers=headers)
            with opener.open(req, timeout=3.0) as resp:
                if resp.status == 200:
                    statut_ok = True
        except urllib.error.HTTPError as e:
            raison = f"Géo-restreint / Bloqué (HTTP {e.code})"
        except Exception:
            raison = "Serveur hors ligne (Délai dépassé)"

        Clock.schedule_once(
            lambda dt: self._demarrer_video_ui(
                chaine, bouton_clique, id_courant, statut_ok, raison, headers
            ),
            0,
        )

    def _demarrer_video_ui(
        self, chaine, bouton_clique, id_courant, statut_ok, raison, headers
    ):
        chaine["statut"] = statut_ok
        if id_courant != self.tentative_id:
            return

        if not statut_ok:
            bouton_clique.changer_style(
                (0.20, 0.08, 0.11, 1), (0.95, 0.30, 0.38, 0.75)
            )
            self.lbl_status.text = f"{chaine['nom']} : {raison}"
            self.video_container.clear_widgets()
            self.video_container.add_widget(
                Label(
                    text=f"[b][color=f87171]{chaine['nom']} ({chaine['pays']})[/color][/b]\n[size=12sp]{raison}\nCliquez sur 'Scan IA Actives' pour filtrer[/size]",
                    markup=True,
                    halign="center",
                    pos_hint={"center_x": 0.5, "center_y": 0.5},
                )
            )
            return

        bouton_clique.changer_style(
            (0.07, 0.20, 0.16, 1), (0.16, 0.85, 0.55, 0.85)
        )
        self.lbl_status.text = f"LIVE • {chaine['nom']} ({chaine['pays']})"
        self.video_container.clear_widgets()

        ff_headers = (
            f"User-Agent: {headers['User-Agent']}\r\n"
            f"Referer: {headers['Referer']}\r\n"
        )
        ff_opts = {
            "timeout": 4000000,
            "reconnect": 1,
            "reconnect_streamed": 1,
            "headers": ff_headers,
        }
        if PROXY_URL:
            ff_opts["http_proxy"] = PROXY_URL

        self.video_player = Video(
            source=chaine["url"],
            state="play",
            color=(0, 0, 0, 0),
            size_hint=(1, 1),
            pos_hint={"x": 0, "y": 0},
            options={"allow_stretch": True, "ff_opts": ff_opts},
        )
        self.video_player.bind(
            loaded=lambda inst, val: setattr(inst, "color", (1, 1, 1, 1))
            if val
            else None
        )
        self.video_container.add_widget(self.video_player)

    def ouvrir_lecteur_externe(self, instance):
        if not self.url_actuelle:
            self.lbl_status.text = "Sélectionnez d'abord une chaîne !"
            return

        if platform == "android":
            try:
                from jnius import autoclass

                PythonActivity = autoclass("org.kivy.android.PythonActivity")
                Intent = autoclass("android.content.Intent")
                Uri = autoclass("android.net.Uri")

                intent = Intent(Intent.ACTION_VIEW)
                intent.setDataAndType(Uri.parse(self.url_actuelle), "video/*")
                PythonActivity.mActivity.startActivity(intent)
            except Exception as e:
                self.lbl_status.text = f"Erreur Android: {e}"
        else:
            self.lbl_status.text = "Lecteur externe disponible uniquement sur Android"

if __name__ == "__main__":
    TVLiveApp().run()
