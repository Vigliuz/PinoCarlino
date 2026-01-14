import asyncio
import signal
import sys
import threading
import random
import os # Necessario per Render
from datetime import datetime, timedelta, time
from http.server import HTTPServer, BaseHTTPRequestHandler # Necessario per Render

import pytz
import requests
import urllib3
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, ReplyKeyboardMarkup, BotCommand
from telegram.request import HTTPXRequest
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes, CallbackQueryHandler, MessageHandler, filters
from bs4 import BeautifulSoup

# Disabilita gli avvisi di sicurezza per SSL non verificato
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

# ================= CONFIGURAZIONE =================
TOKEN = "8443295856:AAG0NklUkcjo3pnJcuMf5J6YdO1SXXYqCmk"
# CHAT_ID rimosso come costante globale fissa se vuoi che risponda a chiunque, 
# ma lo teniamo per i compleanni/avvisi globali
CHAT_ID = -1003682366479 
FUSO_ORARIO = pytz.timezone("Europe/Rome")
URL_PASTI = "https://mycollegeapp.rui.it/pastiresidenza/ZGVsbGVwZXNjaGllcmVh"

# ================= GLOBALS =================
USER_BALANCE = {}
BLACKJACK_GAMES = {}
POMODORO_TASKS = {} 
USER_POMODORO_STATE = {} 
SOSTITUZIONI = {} 
USER_SUB_STATE = {}

SEMI = ['♥️', '♦️', '♣️', '♠️']
VALORI = ['2', '3', '4', '5', '6', '7', '8', '9', '10', 'J', 'Q', 'K', 'A']

# ================= MENU TASTIERA (LAYOUT) =================
KB_START = [["🚀 Avvia"]]

KB_MAIN = [
    ["🍽 Pasti", "🧹 Pulizie"],
    ["📞 Centralino", "🎰 Svago"],
    ["🍅 Studio", "ℹ️ Info"]
]

KB_PASTI = [
    ["☀️ Pranzo Presenti", "🌙 Cena Presenti"],
    ["☀️ Pranzo Assenti", "🌙 Cena Assenti"],
    ["🔙 Indietro"]
]

KB_PULIZIE = [
    ["🧹 Dove puliscono ora?", "📅 Pulizie Domani"],
    ["🔙 Indietro"]
]

KB_CENTRALINO = [
    ["📞 Chi c'è ora?", "📅 Turni Oggi"],
    ["🗓 Settimana", "🔄 Sostituzioni"],
    ["🔙 Indietro"]
]

KB_CENTRALINO_SETTIMANA = [
    ["Lunedì", "Martedì", "Mercoledì"],
    ["Giovedì", "Venerdì", "Sabato"],
    ["Domenica", "🔙 Indietro"]
]

KB_CENTRALINO_SOSTITUZIONI = [
    ["➕ Aggiungi Sostituzione", "❌ Rimuovi Sostituzione"],
    ["👀 Lista Sostituzioni attive", "🔙 Indietro"]
]

KB_SVAGO = [
    ["💰 Saldo", "🃏 Blackjack"],
    ["🔙 Indietro"]
]

KB_POMODORO_AULE = [
    ["📚 Aula Studio", "💻 Aula PC"],
    ["🛏 Camera", "🤫 Aula Silenzio"],
    ["🔙 Indietro"]
]

KB_POMODORO_TEMPI = [
    ["🍅 25 + 5 min", "⏳ 50 + 10 min"], 
    ["🧘 90 + 15 min", "⚡ 15 + 2 min"], 
    ["🔙 Indietro"]
]

KB_POMODORO_CICLI = [
    ["🔄 1 Ciclo", "🔄 2 Cicli"],
    ["🔄 3 Cicli", "🔄 4 Cicli"],
    ["🔙 Indietro"]
]

# ================= DATI STATICI =================
ORARI_PULIZIE = {
    0: [("08:30", "09:30", "I Piano"), ("09:30", "11:30", "Stanze"), ("11:30", "12:30", "Piano Terra")],
    1: [("08:30", "09:30", "A2"), ("09:30", "10:30", "Stanze / A1"), ("10:30", "11:30", "Stanze"), ("11:30", "12:30", "Fondi")],
    2: [("08:30", "09:30", "I Piano"), ("09:30", "11:30", "Stanze"), ("11:30", "12:30", "Piano Terra")],
    3: [("08:30", "09:30", "A2"), ("09:30", "11:30", "Stanze"), ("11:30", "12:30", "Fondi")],
    4: [("08:30", "09:30", "I Piano"), ("09:30", "11:30", "Stanze"), ("11:30", "12:30", "A1")]
}

EVENTI = [
    {"titolo": "Incontro con Ing. Cogliolo", "categoria": "Club di Ingegneria", "data": "20/01", "orario": "21:00"},
    {"titolo": "Torneo di Scacchi", "categoria": "Evento Residenza", "data": "25/01", "orario": "18:30"},
]

COMPLEANNI = {
    "04/01": ["Jacopo Passoni"], "20/01": ["Giulio Gambi"], "22/01": ["Francesco Pignataro"],
    "23/01": ["Luca Marchiando"], "15/02": ["Eugenio Parlanti"], "23/02": ["Dario Turla"],
    "23/04": ["Giorgio Zennaro"], "28/04": ["Pietro Vaghi"], "30/04": ["Leonardo Pistocchi"],
    "02/05": ["Simone Giallombardo"], "12/06": ["Edoardo Bedon"], "14/06": ["Alberto Viglione"],
    "07/07": ["Giuseppe Bianchi"], "16/07": ["Alessandro Gentiluomo"], "23/07": ["Simone Lombardo"],
    "25/07": ["Joseph Torre"], "29/08": ["Filippo Tabacco"], "01/09": ["Clément Beteille"],
    "06/09": ["Giacomo Unia Neri"], "17/09": ["Stefano Massucco"], "20/09": ["Nicolò Rossi"],
    "29/09": ["Gabriele Canopoli"], "20/10": ["don Luca Fantini"], "12/11": ["Fabio Doppierio"],
    "15/11": ["Daniele Marcelli"], "16/11": ["Emanuele Ramaglia"], "01/12": ["Matteo Baruffi"]
}

TURNI = {
    "Monday": [("09:00", "11:00", "N. Rossi"), ("11:00", "13:00", "D. Turla"), ("14:30", "17:30", "G. Unia Neri"), ("17:30", "20:00", "M. Baruffi")],
    "Tuesday": [("09:00", "11:00", "S. Giallombardo"), ("11:00", "13:00", "L. Marchiando"), ("14:30", "17:30", "F. Pignataro"), ("17:30", "20:00", "L. Pistocchi")],
    "Wednesday": [("09:00", "11:00", "S. Lombardo"), ("11:00", "13:00", "J. Torre"), ("14:30", "17:30", "G. Canopoli"), ("17:30", "20:00", "E. Bedon")],
    "Thursday": [("09:00", "11:00", "G. Gambi"), ("11:00", "13:00", "A. Viglione"), ("14:30", "17:30", "A. Gentiluomo"), ("17:30", "20:00", "E. Parlanti Garbero")],
    "Friday": [("09:00", "11:00", "D. Marcelli"), ("11:00", "13:00", "E. Ramaglia"), ("14:30", "17:30", "G. Bianchi")],
    "Saturday": [("09:00", "11:00", "J. Passoni")],
    "Sunday": []
}

MAPPA_INPUT_GIORNI = {
    "lunedi": "Monday", "lunedì": "Monday", "martedi": "Tuesday", "martedì": "Tuesday",
    "mercoledi": "Wednesday", "mercoledì": "Wednesday", "giovedi": "Thursday", "giovedì": "Thursday",
    "venerdi": "Friday", "venerdì": "Friday", "sabato": "Saturday", "domenica": "Sunday"
}

TRADUZIONE_OUTPUT_GIORNI = {
    "Monday": "Lunedì", "Tuesday": "Martedì", "Wednesday": "Mercoledì",
    "Thursday": "Giovedì", "Friday": "Venerdì", "Saturday": "Sabato", "Sunday": "Domenica"
}

# ================= HELPER FUNCTIONS =================
def get_current_week_date(target_day_eng):
    now = datetime.now(FUSO_ORARIO)
    current_weekday = now.weekday()
    target_weekday = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"].index(target_day_eng)
    diff = target_weekday - current_weekday
    target_date = now + timedelta(days=diff)
    return target_date.strftime("%Y-%m-%d")

def formatta_data_leggibile(data_str):
    try: return datetime.strptime(data_str, "%Y-%m-%d").strftime("%d/%m")
    except: return data_str

def crea_mazzo():
    mazzo = [(v, s) for v in VALORI for s in SEMI]
    random.shuffle(mazzo)
    return mazzo

def valore_carta(carta):
    val = carta[0]
    if val in ['J', 'Q', 'K']: return 10
    if val == 'A': return 11
    return int(val)

def calcola_punteggio(mano):
    punteggio = sum(valore_carta(c) for c in mano)
    assi = sum(1 for c in mano if c[0] == 'A')
    while punteggio > 21 and assi > 0:
        punteggio -= 10
        assi -= 1
    return punteggio

def formatta_mano(mano):
    return " ".join([f"{c[0]}{c[1]}" for c in mano])

# ================= COMANDI STANDARD =================
async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🍅 *Pomodoro Bot attivo.*\nPremi il pulsante qui sotto per aprire il menu.",
        reply_markup=ReplyKeyboardMarkup(KB_START, resize_keyboard=True),
        parse_mode="Markdown"
    )

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await trmon(update, context)

async def show_buttons_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text(
        "🎛 *Menu Comandi:*",
        reply_markup=ReplyKeyboardMarkup(KB_MAIN, resize_keyboard=True),
        parse_mode="Markdown"
    )

async def trmon(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = (
        "ℹ️ *GUIDA AI COMANDI MANUALI*\n"
        "Puoi usare i bottoni o scrivere questi comandi:\n\n"
        "🛠 *GENERALE*\n"
        "• /pulsanti - Mostra il menu tastiera\n"
        "• /start - Riavvia il bot\n\n"
        "📞 *CENTRALINO*\n"
        "• /centralinista - Chi c'è ora\n"
        "• /centralinista [giorno]\n\n"
        "🧹 *PULIZIE*\n"
        "• /pulizie\n"
        "• /pulizie domani\n\n"
        "🍽 *MENSA*\n"
        "• /pranzo (o /cena)\n"
        "• /pranzo presenti\n"
        "• /pranzo assenti\n\n"
        "🍅 *STUDIO*\n"
        "• /pomodoro [aula] [min] [pausa] [cicli]\n\n"
        "⚽️ *SVAGO*\n"
        "• /calcetto [data] [ora]\n"
        "• /blackjack [puntata]\n"
        "• /saldo"
    )
    await update.message.reply_text(msg, parse_mode="Markdown")

# --- BLACKJACK ---
async def saldo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    bal = USER_BALANCE.get(uid, 100)
    USER_BALANCE[uid] = bal
    await update.message.reply_text(f"💰 Saldo: *{bal}$*", parse_mode="Markdown")

async def blackjack_start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    if uid not in USER_BALANCE: USER_BALANCE[uid] = 100
    if uid in BLACKJACK_GAMES:
        await update.message.reply_text("⚠️ Finisci la partita in corso!")
        return
    try: puntata = int(context.args[0]) if context.args else 10
    except: await update.message.reply_text("❌ Numero non valido."); return

    if puntata <= 0 or puntata > USER_BALANCE[uid]:
        await update.message.reply_text(f"💸 Fondi insufficienti (Saldo: {USER_BALANCE[uid]}$)"); return

    USER_BALANCE[uid] -= puntata
    mazzo = crea_mazzo()
    BLACKJACK_GAMES[uid] = {'deck': mazzo, 'player_hand': [mazzo.pop(), mazzo.pop()], 'dealer_hand': [mazzo.pop(), mazzo.pop()], 'bet': puntata}
    await invia_tavolo_blackjack(update, context, uid, primo_turno=True)

async def invia_tavolo_blackjack(update, context, uid, primo_turno=False, game_over=False):
    game = BLACKJACK_GAMES[uid]
    p_g = calcola_punteggio(game['player_hand'])
    if primo_turno and not game_over:
        c = game['dealer_hand'][0]
        txt_b = f"🃏 {c[0]}{c[1]} | 🎴 Coperta"
    else:
        txt_b = f"{formatta_mano(game['dealer_hand'])} ({calcola_punteggio(game['dealer_hand'])})"

    msg = f"🎰 *BJ* | Bet: {game['bet']}$\n👤 *Tu*: {formatta_mano(game['player_hand'])} ({p_g})\n🏦 *Banco*: {txt_b}\n\n"
    kb = []
    if not game_over:
        kb = [[InlineKeyboardButton("🃏 Carta", callback_data="bj_hit"), InlineKeyboardButton("✋ Sto", callback_data="bj_stand")],
              [InlineKeyboardButton("💰 Raddoppio", callback_data="bj_double")]]
    else:
        p_b = calcola_punteggio(game['dealer_hand'])
        if p_g > 21: msg += "💥 *SBALLATO!*"
        elif p_b > 21 or p_g > p_b:
            USER_BALANCE[uid] += game['bet']*2
            msg += "🎉 *VINTO!*"
        elif p_g < p_b: msg += "📉 *PERSO!*"
        else:
            USER_BALANCE[uid] += game['bet']
            msg += "🤝 *PAREGGIO!*"
        msg += f"\n💰 Saldo: {USER_BALANCE[uid]}$"
        del BLACKJACK_GAMES[uid]

    markup = InlineKeyboardMarkup(kb) if kb else None
    if update.callback_query: await update.callback_query.edit_message_text(msg, reply_markup=markup, parse_mode="Markdown")
    else: await context.bot.send_message(update.effective_chat.id, msg, reply_markup=markup, parse_mode="Markdown")

async def blackjack_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    uid = query.from_user.id
    await query.answer()
    if uid not in BLACKJACK_GAMES: return
    game = BLACKJACK_GAMES[uid]
    if query.data == "bj_hit":
        game['player_hand'].append(game['deck'].pop())
        await invia_tavolo_blackjack(update, context, uid, game_over=calcola_punteggio(game['player_hand']) > 21)
    elif query.data == "bj_stand":
        while calcola_punteggio(game['dealer_hand']) < 17: game['dealer_hand'].append(game['deck'].pop())
        await invia_tavolo_blackjack(update, context, uid, game_over=True)
    elif query.data == "bj_double":
        if USER_BALANCE[uid] < game['bet']: return
        USER_BALANCE[uid] -= game['bet']; game['bet'] *= 2; game['player_hand'].append(game['deck'].pop())
        while calcola_punteggio(game['dealer_hand']) < 17: game['dealer_hand'].append(game['deck'].pop())
        await invia_tavolo_blackjack(update, context, uid, game_over=True)

# --- PULIZIE ---
async def pulizie(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    now = datetime.now(FUSO_ORARIO)
    if not args:
        g_idx = now.weekday()
        if g_idx not in ORARI_PULIZIE:
            await update.message.reply_text("🧹 Nessuna pulizia oggi (Weekend).")
            return
        ora = now.strftime("%H:%M")
        for ini, fin, luogo in ORARI_PULIZIE[g_idx]:
            if ini <= ora < fin:
                await update.message.reply_text(f"🧹 *ORA ({ini}-{fin})*: {luogo}", parse_mode="Markdown")
                return
        await update.message.reply_text("🧹 Nessuna pulizia in questo momento.")
        return
    if "domani" in args:
        g_idx = (now.weekday() + 1) % 7
        if g_idx not in ORARI_PULIZIE:
            await update.message.reply_text("🧹 Domani niente pulizie.")
            return
        msg = "📅 *Pulizie Domani:*\n"
        for ini, fin, luogo in ORARI_PULIZIE[g_idx]:
            msg += f"• {ini}-{fin}: {luogo}\n"
        await update.message.reply_text(msg, parse_mode="Markdown")

# --- CENTRALINO ---
def get_turni_with_substitutions(day_eng, date_str):
    base_turni = TURNI.get(day_eng, [])
    final_turni = []
    for ini, fin, nome in base_turni:
        key = f"{date_str}_{ini}"
        if key in SOSTITUZIONI:
            nome_visualizzato = f"🔄 {SOSTITUZIONI[key]} (Sost. {nome})"
        else:
            nome_visualizzato = nome
        final_turni.append((ini, fin, nome_visualizzato))
    return final_turni

async def centralinista(update: Update, context: ContextTypes.DEFAULT_TYPE):
    args = context.args
    if not args:
        now = datetime.now(FUSO_ORARIO)
        g = now.strftime("%A")
        data_oggi = now.strftime("%Y-%m-%d")
        ora = now.strftime("%H:%M")
        turni_oggi = get_turni_with_substitutions(g, data_oggi)
        for ini, fin, nome in turni_oggi:
            if ini <= ora < fin:
                await update.message.reply_text(f"📞 Centralino ora: *{nome}*", parse_mode="Markdown")
                return
        await update.message.reply_text("📞 Nessuno in turno ora.")
        return
    if args[0].lower() in MAPPA_INPUT_GIORNI:
        g_eng = MAPPA_INPUT_GIORNI[args[0].lower()]
        data_giorno = get_current_week_date(g_eng)
        turni = get_turni_with_substitutions(g_eng, data_giorno)
        msg = f"📅 *Turni {TRADUZIONE_OUTPUT_GIORNI[g_eng]} ({formatta_data_leggibile(data_giorno)})*\n"
        if not turni: msg += "_Nessun turno previsto._"
        else:
            for ini, fin, nome in turni: msg += f"• {ini}-{fin}: {nome}\n"
        await update.message.reply_text(msg, parse_mode="Markdown")

# --- CALCETTO & EVENTI ---
async def calcetto(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 2: return
    await context.bot.send_poll(update.effective_chat.id, f"⚽️ CALCETTO {context.args[0]} @ {context.args[1]}", ["Ci sono", "Pacco"], is_anonymous=False)

async def eventi(update: Update, context: ContextTypes.DEFAULT_TYPE):
    msg = "📅 *EVENTI*\n\n"
    for e in EVENTI: msg += f"🔹 {e['titolo']} ({e['data']} {e['orario']})\n"
    await update.message.reply_text(msg, parse_mode="Markdown")

# --- PASTI (Aggiornato per debug e Render) ---
async def analizza_pasti(tipo):
    try:
        r = await asyncio.get_event_loop().run_in_executor(
            None, 
            lambda: requests.get(URL_PASTI, timeout=10, verify=False)
        )
        if r.status_code != 200: 
            return None, f"Errore HTTP {r.status_code}"
        soup = BeautifulSoup(r.text, 'html.parser')
        dati = {"1":[], "2":[], "3":[], "4":[], "5":[]}
        for row in soup.select('tr'):
            n = row.select_one('.label')
            c = row.select_one(f'td.{tipo}')
            if n and c and c.get('data-status') in dati: 
                dati[c.get('data-status')].append(n.text.strip())
        return dati, None
    except requests.exceptions.ProxyError:
        return None, "🚫 Blocco Proxy (Se sei su PythonAnywhere free)"
    except Exception as e:
        return None, f"⚠️ Errore generico: {str(e)}"

async def pranzo(update: Update, context: ContextTypes.DEFAULT_TYPE):
    dati, errore = await analizza_pasti('p')
    if errore:
        await update.message.reply_text(f"❌ *Errore Mensa*: `{errore}`", parse_mode="Markdown")
        return
    args = context.args
    if args and "presenti" in args:
        msg = "🍽 *PRANZO - PRESENTI*\n" + "\n".join(dati['2'])
        await update.message.reply_text(msg[:4000], parse_mode="Markdown")
    elif args and "assenti" in args:
        msg = "🍽 *PRANZO - ASSENTI*\n" + "\n".join(dati['3'])
        await update.message.reply_text(msg[:4000], parse_mode="Markdown")
    else:
        await update.message.reply_text(f"🍽 *PRANZO*\n✅ Pres: {len(dati['2'])}\n❌ Ass: {len(dati['3'])}\n🥡 Vass: {len(dati['4'])}", parse_mode="Markdown")

async def cena(update: Update, context: ContextTypes.DEFAULT_TYPE):
    dati, errore = await analizza_pasti('c')
    if errore:
        await update.message.reply_text(f"❌ *Errore Mensa*: `{errore}`", parse_mode="Markdown")
        return
    args = context.args
    if args and "presenti" in args:
        msg = "🍽 *CENA - PRESENTI*\n" + "\n".join(dati['2'])
        await update.message.reply_text(msg[:4000], parse_mode="Markdown")
    elif args and "assenti" in args:
        msg = "🍽 *CENA - ASSENTI*\n" + "\n".join(dati['3'])
        await update.message.reply_text(msg[:4000], parse_mode="Markdown")
    else:
        await update.message.reply_text(f"🍽 *CENA*\n✅ Pres: {len(dati['2'])}\n❌ Ass: {len(dati['3'])}\n🥡 Vass: {len(dati['4'])}", parse_mode="Markdown")

# --- POMODORO WORKER ---
async def pomodoro_worker(context, chat_id, aula, studio, pausa, cicli):
    try:
        for i in range(1, cicli+1):
            await context.bot.send_message(chat_id, f"🍅 *{aula}*: Start Ciclo {i}/{cicli}\n🔥 Studio: {studio} min", parse_mode="Markdown")
            await asyncio.sleep(studio * 60)
            if i < cicli:
                await context.bot.send_message(chat_id, f"☕ *{aula}*: Pausa\n💤 Relax: {pausa} min", parse_mode="Markdown")
                await asyncio.sleep(pausa * 60)
        await context.bot.send_message(chat_id, f"✅ *{aula}*: Pomodoro Terminato!", parse_mode="Markdown")
    except asyncio.CancelledError: pass
    finally:
        if aula in POMODORO_TASKS: del POMODORO_TASKS[aula]

async def pomodoro_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 4: 
        await update.message.reply_text("Uso: /pomodoro aula min pausa cicli")
        return
    aula = context.args[0]
    m, p, c = map(int, context.args[1:])
    if aula in POMODORO_TASKS:
        await update.message.reply_text("⚠️ Aula occupata.")
        return
    task = asyncio.create_task(pomodoro_worker(context, update.effective_chat.id, aula, m, p, c))
    POMODORO_TASKS[aula] = task
    await update.message.reply_text(f"🍅 Start manuale in {aula}")

# ================= BUTTON HANDLER (LOGICA MENU) =================
async def handle_menu_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    text = update.message.text
    user_id = update.effective_user.id

    if text == "🔙 Indietro":
        if user_id in USER_POMODORO_STATE: del USER_POMODORO_STATE[user_id]
        if user_id in USER_SUB_STATE: del USER_SUB_STATE[user_id]
        await update.message.reply_text("Menu Principale:", reply_markup=ReplyKeyboardMarkup(KB_MAIN, resize_keyboard=True))
        return

    if text == "🚀 Avvia":
        await update.message.reply_text("Scegli categoria:", reply_markup=ReplyKeyboardMarkup(KB_MAIN, resize_keyboard=True))
        return
    elif text == "🍽 Pasti":
        await update.message.reply_text("Gestione Mensa:", reply_markup=ReplyKeyboardMarkup(KB_PASTI, resize_keyboard=True))
        return
    elif text == "🧹 Pulizie":
        await update.message.reply_text("Info Pulizie:", reply_markup=ReplyKeyboardMarkup(KB_PULIZIE, resize_keyboard=True))
        return
    elif text == "🎰 Svago":
        await update.message.reply_text("Giochi e Relax:", reply_markup=ReplyKeyboardMarkup(KB_SVAGO, resize_keyboard=True))
        return
    elif text == "📞 Centralino":
        await update.message.reply_text("Gestione Centralino:", reply_markup=ReplyKeyboardMarkup(KB_CENTRALINO, resize_keyboard=True))
        return
    elif text == "ℹ️ Info":
        await trmon(update, context)
        return

    if text == "📞 Chi c'è ora?":
        context.args = [] 
        await centralinista(update, context)
        return
    elif text == "📅 Turni Oggi":
        now = datetime.now(FUSO_ORARIO)
        for k, v in MAPPA_INPUT_GIORNI.items():
            if v == now.strftime("%A"):
                context.args = [k]; break
        await centralinista(update, context)
        return
    elif text == "🗓 Settimana":
        if user_id in USER_SUB_STATE: del USER_SUB_STATE[user_id]
        await update.message.reply_text("Seleziona il giorno:", reply_markup=ReplyKeyboardMarkup(KB_CENTRALINO_SETTIMANA, resize_keyboard=True))
        return
    elif text == "🔄 Sostituzioni":
        await update.message.reply_text("Gestione Sostituzioni:", reply_markup=ReplyKeyboardMarkup(KB_CENTRALINO_SOSTITUZIONI, resize_keyboard=True))
        return

    if text == "➕ Aggiungi Sostituzione":
        USER_SUB_STATE[user_id] = {"step": "giorno"}
        await update.message.reply_text("📅 Seleziona il giorno:", reply_markup=ReplyKeyboardMarkup(KB_CENTRALINO_SETTIMANA, resize_keyboard=True))
        return
    elif text == "❌ Rimuovi Sostituzione":
        await update.message.reply_text("⚠️ Funzione rimozione manuale in sviluppo.")
        return
    elif text == "👀 Lista Sostituzioni attive":
        if not SOSTITUZIONI: await update.message.reply_text("✅ Nessuna sostituzione attiva.")
        else:
            msg = "🔄 *SOSTITUZIONI ATTIVE*\n\n"
            for key, nome in SOSTITUZIONI.items():
                data, ora = key.split('_')
                msg += f"🗓 {formatta_data_leggibile(data)} ore {ora} -> *{nome}*\n"
            await update.message.reply_text(msg, parse_mode="Markdown")
        return

    if user_id in USER_SUB_STATE:
        state = USER_SUB_STATE[user_id]
        if state["step"] == "giorno":
            giorno_input = text.lower()
            if giorno_input not in MAPPA_INPUT_GIORNI: return 
            g_eng = MAPPA_INPUT_GIORNI[giorno_input]
            data_giorno = get_current_week_date(g_eng)
            state["giorno_eng"] = g_eng
            state["data"] = data_giorno
            turni_giorno = TURNI.get(g_eng, [])
            if not turni_giorno:
                await update.message.reply_text("❌ Nessun turno.", reply_markup=ReplyKeyboardMarkup(KB_CENTRALINO_SOSTITUZIONI, resize_keyboard=True))
                del USER_SUB_STATE[user_id]
                return
            kb_orari = []
            row = []
            for ini, fin, _ in turni_giorno:
                row.append(f"🕒 {ini}")
                if len(row) == 2: kb_orari.append(row); row = []
            if row: kb_orari.append(row)
            kb_orari.append(["🔙 Indietro"])
            state["step"] = "ora"
            await update.message.reply_text(f"🕒 Seleziona l'orario:", reply_markup=ReplyKeyboardMarkup(kb_orari, resize_keyboard=True))
            return
        elif state["step"] == "ora":
            if "🕒" not in text:
                 await update.message.reply_text("⚠️ Orario non valido.")
                 return
            ora_scelta = text.replace("🕒 ", "").strip()
            state["ora"] = ora_scelta
            state["step"] = "nome"
            await update.message.reply_text(f"✍️ Scrivi il *NOME* del sostituto:", reply_markup=ReplyKeyboardMarkup([["🔙 Indietro"]], resize_keyboard=True), parse_mode="Markdown")
            return
        elif state["step"] == "nome":
            nuovo_nome = text.strip()
            key = f"{state['data']}_{state['ora']}"
            SOSTITUZIONI[key] = nuovo_nome
            await update.message.reply_text(f"✅ *Salvato!*\n📅 {formatta_data_leggibile(state['data'])} {state['ora']}\n👤 {nuovo_nome}", reply_markup=ReplyKeyboardMarkup(KB_CENTRALINO_SOSTITUZIONI, resize_keyboard=True), parse_mode="Markdown")
            del USER_SUB_STATE[user_id]
            return

    if text.lower() in MAPPA_INPUT_GIORNI:
        context.args = [text.lower()]
        await centralinista(update, context)
        return

    # Pomodoro
    if text == "🍅 Studio":
        USER_POMODORO_STATE[user_id] = {} 
        await update.message.reply_text("📍 *1/3: Dove studi?*", reply_markup=ReplyKeyboardMarkup(KB_POMODORO_AULE, resize_keyboard=True), parse_mode="Markdown")
        return
    aule_note = ["Aula Studio", "Aula PC", "Camera", "Aula Silenzio"]
    if any(a in text for a in aule_note):
        aula = next(a for a in aule_note if a in text)
        USER_POMODORO_STATE[user_id] = {"aula": aula}
        await update.message.reply_text(f"✅ *{aula}*\n⏱ *2/3: Scegli tempo*", reply_markup=ReplyKeyboardMarkup(KB_POMODORO_TEMPI, resize_keyboard=True), parse_mode="Markdown")
        return
    if "min" in text and "+" in text:
        if user_id not in USER_POMODORO_STATE:
            await update.message.reply_text("⚠️ Ricomincia da Studio.", reply_markup=ReplyKeyboardMarkup(KB_MAIN, resize_keyboard=True))
            return
        try:
            parti = text.split("+")
            studio = int(''.join(filter(str.isdigit, parti[0])))
            pausa = int(''.join(filter(str.isdigit, parti[1])))
            USER_POMODORO_STATE[user_id]["studio"] = studio
            USER_POMODORO_STATE[user_id]["pausa"] = pausa
            await update.message.reply_text(f"⏱ *{studio}/{pausa}*\n🔄 *3/3: Quanti cicli?*", reply_markup=ReplyKeyboardMarkup(KB_POMODORO_CICLI, resize_keyboard=True), parse_mode="Markdown")
        except: pass
        return
    if "Ciclo" in text or "Cicli" in text:
        if user_id not in USER_POMODORO_STATE or "studio" not in USER_POMODORO_STATE[user_id]:
             await update.message.reply_text("⚠️ Errore sequenza.", reply_markup=ReplyKeyboardMarkup(KB_MAIN, resize_keyboard=True))
             return
        try:
            cicli = int(''.join(filter(str.isdigit, text)))
            dati = USER_POMODORO_STATE[user_id]
            if dati["aula"] in POMODORO_TASKS:
                await update.message.reply_text(f"⚠️ Timer già attivo in {dati['aula']}!", parse_mode="Markdown")
            else:
                task = asyncio.create_task(pomodoro_worker(context, update.effective_chat.id, dati["aula"], dati["studio"], dati["pausa"], cicli))
                POMODORO_TASKS[dati["aula"]] = task
                await update.message.reply_text(f"🍅 *AVVIATO!* {dati['aula']}", reply_markup=ReplyKeyboardMarkup(KB_MAIN, resize_keyboard=True), parse_mode="Markdown")
            del USER_POMODORO_STATE[user_id]
        except Exception as e: await update.message.reply_text(f"❌ Errore: {e}")
        return

    # Comandi Diretti
    if text == "☀️ Pranzo Presenti":
        context.args = ["presenti"]
        await pranzo(update, context)
    elif text == "🌙 Cena Presenti":
        context.args = ["presenti"]
        await cena(update, context)
    elif text == "☀️ Pranzo Assenti":
        context.args = ["assenti"]
        await pranzo(update, context)
    elif text == "🌙 Cena Assenti":
        context.args = ["assenti"]
        await cena(update, context)
    elif text == "🧹 Dove puliscono ora?":
        context.args = []
        await pulizie(update, context)
    elif text == "📅 Pulizie Domani":
        context.args = ["domani"]
        await pulizie(update, context)
    elif text == "💰 Saldo":
        await saldo(update, context)
    elif text == "🃏 Blackjack":
        context.args = ["10"]
        await blackjack_start(update, context)

# ================= SERVER WEB PER RENDER =================
class SimpleHTTPRequestHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.end_headers()
        self.wfile.write(b'Bot is running!')

def start_server():
    port = int(os.environ.get("PORT", 8080))
    server = HTTPServer(('0.0.0.0', port), SimpleHTTPRequestHandler)
    server.serve_forever()

# ================= MAIN =================
async def check_compleanni(context: ContextTypes.DEFAULT_TYPE):
    t = datetime.now(FUSO_ORARIO).strftime("%d/%m")
    if t in COMPLEANNI:
        for n in COMPLEANNI[t]: await context.bot.send_message(CHAT_ID, f"🎉 *AUGURI {n.upper()}!*", parse_mode="Markdown")

async def post_init(app):
    await app.bot.send_message(chat_id=CHAT_ID, text="🤖 *Bot acceso*", parse_mode="Markdown")
    commands = [
        BotCommand("pulsanti", "Menu tastiera"),
        BotCommand("centralinista", "Turni portineria"),
        BotCommand("pulizie", "Orari pulizie"),
        BotCommand("pranzo", "Mensa pranzo"),
        BotCommand("cena", "Mensa cena"),
        BotCommand("pomodoro", "Timer studio"),
        BotCommand("calcetto", "Sondaggio sport"),
        BotCommand("eventi", "Eventi"),
        BotCommand("blackjack", "Gioco"),
        BotCommand("trmon", "Guida completa")
    ]
    await app.bot.set_my_commands(commands)
    if app.job_queue: app.job_queue.run_daily(check_compleanni, time(8, 0, tzinfo=FUSO_ORARIO))

def main():
    # Avvia il server web in un thread separato (per Render)
    threading.Thread(target=start_server, daemon=True).start()

    request = HTTPXRequest(http_version="1.1", connection_pool_size=8, read_timeout=20, write_timeout=20)
    app = ApplicationBuilder().token(TOKEN).request(request).post_init(post_init).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("pulsanti", show_buttons_command))
    
    app.add_handler(CommandHandler("eventi", eventi))
    app.add_handler(CommandHandler("calcetto", calcetto))
    app.add_handler(CommandHandler("pulizie", pulizie))
    app.add_handler(CommandHandler("pomodoro", pomodoro_command))
    app.add_handler(CommandHandler("trmon", trmon))
    app.add_handler(CommandHandler("centralinista", centralinista))
    app.add_handler(CommandHandler("pranzo", pranzo))
    app.add_handler(CommandHandler("cena", cena))
    app.add_handler(CommandHandler("blackjack", blackjack_start))
    app.add_handler(CommandHandler("saldo", saldo))
    app.add_handler(CallbackQueryHandler(blackjack_callback, pattern="^bj_"))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_menu_click))

    print("Bot avviato...")
    app.run_polling()

if __name__ == "__main__":
    main()