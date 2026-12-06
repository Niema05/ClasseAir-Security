import sys
from pathlib import Path

import streamlit as st
from influxdb_client.client.exceptions import InfluxDBError


APP_DIR = Path(__file__).resolve().parent
ROOT_DIR = APP_DIR.parent
sys.path.insert(0, str(ROOT_DIR / "04_Availability"))

from app_logic import measurement_status, visible_estimate
from audit import AuditLog, run_action
from auth import authenticate, load_user_directory
from influx_measurements import read_latest_measurement
from mqtt_actions import send_led_command
from roles import has_permission


USERS_FILE = APP_DIR / "users.json"
AUDIT_FILE = APP_DIR / "audit.jsonl"

st.set_page_config(page_title="ClasseAir+ — Simulation", page_icon="🌬️")
st.title("ClasseAir+ — tableau de bord")
st.warning("SIMULATION — CO2 synthétique ; aucun capteur CO2 réel.")
audit = AuditLog(path=AUDIT_FILE)

if "actor" not in st.session_state:
    with st.form("login"):
        username = st.text_input("Utilisateur")
        password = st.text_input("Mot de passe", type="password")
        submitted = st.form_submit_button("Connexion")
    if submitted:
        try:
            directory = load_user_directory(USERS_FILE)
            actor = authenticate(username, password, directory)
        except (OSError, ValueError) as error:
            st.error(f"Annuaire indisponible ou invalide : {error}")
        else:
            if actor is None:
                st.error("Connexion refusée.")
            else:
                st.session_state["actor"] = actor
                st.rerun()
    st.stop()

actor = st.session_state["actor"]
st.sidebar.write(f"Connecté : {actor['username']} ({actor['role']})")
if st.sidebar.button("Déconnexion"):
    del st.session_state["actor"]
    st.rerun()

available_pages = ["Tableau de bord"]
if has_permission(actor["role"], "view_audit_log"):
    available_pages.append("Journal d'audit")
page = st.sidebar.radio("Page", available_pages)

if page == "Journal d'audit":
    def read_audit_log():
        if not AUDIT_FILE.exists():
            return "Aucune entrée de journal pour le moment."
        return AUDIT_FILE.read_text(encoding="utf-8")

    try:
        contents = run_action(
            actor,
            "view_audit_log",
            read_audit_log,
            audit,
        )
    except PermissionError as error:
        st.error(str(error))
        st.stop()
    st.code(contents, language="json")
    st.stop()

try:
    measurement = run_action(
        actor,
        "view_dashboard",
        read_latest_measurement,
        audit,
    )
except PermissionError as error:
    st.error(str(error))
    st.stop()
except (InfluxDBError, OSError, RuntimeError, ValueError) as error:
    st.error(f"Mesures InfluxDB indisponibles : {error}")
    measurement = None

if not has_permission(actor["role"], "view_measurements"):
    st.info("Votre rôle ne permet pas de consulter les mesures.")
    st.stop()
try:
    run_action(actor, "view_measurements", lambda: None, audit)
except PermissionError as error:
    st.error(str(error))
    st.stop()

st.button("Actualiser les mesures")

status = measurement_status(measurement)
estimate = visible_estimate(measurement, status)
if measurement is None:
    st.info("Aucune mesure reçue depuis InfluxDB.")
elif status["fresh"] and status["valid"]:
    st.success(f"Données fraîches ({status['age_seconds']:.1f} s)")
    st.caption(f"Salle : {measurement['room']}")
    st.metric("CO2 synthétique", f"{measurement['co2']} ppm")
    st.metric("Température intérieure simulée", f"{measurement['temperature']} °C")
    st.metric("Humidité DHT22 simulée", f"{measurement['humidity']} %")
    if estimate is not None:
        st.metric("Estimation", estimate)
else:
    st.error("Données périmées ou invalides")
    st.info("Aucune estimation n'est affichée.")

st.caption(
    "Les mesures sont lues dans InfluxDB. Le sketch Wokwi doit encore publier "
    "le payload MQTT attendu pour alimenter cette interface."
)
if has_permission(actor["role"], "send_led_command"):
    state = st.selectbox("Commande LED (climatisation)", ("on", "off"))
    if st.button("Envoyer la commande"):
        try:
            run_action(
                actor,
                "send_led_command",
                lambda: send_led_command(state),
                audit,
            )
        except (OSError, RuntimeError, ValueError, ImportError) as error:
            st.error(f"Commande non confirmée : {error}")
        else:
            st.success("Commande MQTT acquittée par le broker.")
