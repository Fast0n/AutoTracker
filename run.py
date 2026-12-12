import logging
import os
import csv
from datetime import date
from telegram import Bot, ReplyKeyboardRemove, Update, ReplyKeyboardMarkup
from telegram.ext import (
    CallbackContext,
    CommandHandler,
    ConversationHandler,
    Filters,
    MessageHandler,
    Updater,
)
import pandas as pd
from config import start_msg, token, api_carburanti
from graph_maker import make_bg, make_graph
from pid.decorator import pidfile

bot = Bot(token)

logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

ALIMENTAZIONE, CONSUMI, REGIONE = range(3)


def make_user(id_user):
    file_path = f"data_info/{id_user}.csv"
    with open(file_path, mode="w", newline="") as file_csv:
        writer = csv.DictWriter(file_csv, fieldnames=["km", "date", "value"])
        writer.writeheader()


def get_km(id_user):
    message = ""
    array = []
    array2 = []
    file_path = f"data_info/{id_user}.csv"

    with open(file_path, newline="", encoding="utf-8") as csvfile:
        csvreader = csv.DictReader(csvfile)
        data = list(csvreader)

    for row in data:
        if "Contachilometri" in row["value"]:
            array.append(row["date"])
            array2.append(int(row["km"]))

    if not array2:
        return "", "0"

    make_graph(array, array2, id_user)

    text1 = f"{array2[-1]:,}".replace(",", ".")
    message += f"KM totali: `{text1}`\n"

    try:
        text2 = f"{array2[-1] - array2[-2]:,}".replace(",", ".")
        message += f"KM rispetto allo scorso mese: `{text2}`\n"
    except IndexError:
        text2 = "0"
        pass

    array_len = len(array)
    text3 = f"{int((array2[-1] - array2[0]) / array_len):,}".replace(",", ".")
    text4 = f"{array2[-1] - array2[0]:,}".replace(",", ".")

    message += f"KM in media al mese: `{text3}`\n"
    message += f"KM percorsi dal monitoraggio: `{text4}`\n"

    make_bg(id_user, text1, text2, text3, text4)

    return message, format(array2[-1])


def add_kilometers(id_user, date, km, choice):
    choice = choice.title()
    file_path = f"data_info/{id_user}.csv"
    new_row = [km, date, choice]

    with open(file_path, "r", newline="") as file_csv:
        reader = csv.reader(file_csv)
        rows = list(reader)

    # Stesso giorno e stesso tipo di voce: aggiorna invece di duplicare
    if len(rows) > 1 and rows[-1][1] == date and rows[-1][2] == choice:
        rows[-1][0] = km
    else:
        rows.append(new_row)

    with open(file_path, "w", newline="") as file_csv:
        writer = csv.writer(file_csv)
        writer.writerows(rows)


def start(update: Update, context: CallbackContext) -> None:
    update.message.reply_text(start_msg, parse_mode="Markdown")


CHOICE, SEND_RESULT = range(2)

def start_search(update: Update, context: CallbackContext) -> int:
    context.user_data["last_search"] = {}
    reply_keyboard = [["Contachilometri", "Tagliando", "Ad-Blue"]]
    update.message.reply_text(
        "Cosa vuoi aggiungere?",
        reply_markup=ReplyKeyboardMarkup(reply_keyboard, one_time_keyboard=True)
    )
    return CHOICE

def choice(update: Update, context: CallbackContext) -> int:
    choice = update.message.text.lower()
    context.user_data["last_search"]["choice"] = choice
    update.message.reply_text("*Inserisci KM della tua auto*", parse_mode="Markdown")
    return SEND_RESULT




def send_result(update: Update, context: CallbackContext) -> int:
    choice = context.user_data["last_search"]["choice"]
    response = update.message.text.replace(".", "")
    context.user_data["last_search"]["username"] = response

    reply_markup = ""
    if "/" in response:
        update.message.reply_text(
            "*Qualcosa è andato storto 😕*",
            reply_markup=ReplyKeyboardRemove(),
            parse_mode="Markdown",
        )
        return ConversationHandler.END

    context.user_data["last_message"] = bot.send_message(
        chat_id=update.message.chat_id,
        text="*Aggiungo...*",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )

    if response.isdigit():
        if not os.path.isfile(f"data_info/{update.message.chat_id}.csv"):
            # Solo per utenti nuovi: prima il file veniva ricreato (e svuotato)
            # a ogni errore di lettura
            make_user(update.message.chat_id)
        try:
            result_message, result_km = get_km(update.message.chat_id)
        except Exception as e:
            logger.warning("Lettura dati utente fallita: %s", e)
            result_km = "0"

        if int(result_km) > int(response):
            last_message = context.user_data["last_message"]
            bot.delete_message(
                chat_id=update.effective_chat.id, message_id=last_message.message_id
            )
            context.user_data["last_message"] = bot.send_message(
                chat_id=update.message.chat_id,
                text="*KM minori rispetto ai precedenti, riprova...*",
                parse_mode="Markdown",
            )

        else:
            add_kilometers(update.message.chat_id, str(date.today()), response, choice)
            last_message = context.user_data["last_message"]
            bot.delete_message(
                chat_id=update.effective_chat.id, message_id=last_message.message_id
            )
            result_message, result_km = get_km(update.message.chat_id)
            context.user_data["last_message"] = result_message
            bot.send_photo(
                chat_id=update.message.chat_id,
                photo=open(
                    f"{os.getcwd()}/data_info/{update.message.chat_id}.png", "rb"
                ),
                caption=result_message,
                reply_markup=reply_markup,
                parse_mode="Markdown",
            )
            return ConversationHandler.END
    else:
        last_message = context.user_data["last_message"]
        bot.delete_message(
            chat_id=update.effective_chat.id, message_id=last_message.message_id
        )
        context.user_data["last_message"] = bot.send_message(
            chat_id=update.message.chat_id,
            text="*Inserisci un numero non una stringa, riprova...*",
            parse_mode="Markdown",
        )


def garage_search(update, context):
    update.message.reply_text(
        "Benvenuto nel tuo garage, aiutami a capire come sistemare i tuoi dati, ti farò una serie di domande per profilare meglio le statistiche.\n\nIniziamo dal tipo di alimentazione del tuo veicolo. (es. Gasolio, Benzina, GPL, Metano)"
    )
    return ALIMENTAZIONE


def alimentazione(update, context):
    tipo_alimentazione = update.message.text.lower()
    if tipo_alimentazione in ["gasolio", "gpl", "benzina", "metano"]:
        context.user_data["alimentazione"] = tipo_alimentazione.capitalize()
        update.message.reply_text(
            f"Ottimo! Ora dimmi i consumi espressi in km/l. (es. 11)"
        )
        return CONSUMI
    else:
        update.message.reply_text(
            "Per favore, inserisci un tipo di alimentazione valido (gasolio, gpl, benzina, metano)."
        )
        return ALIMENTAZIONE


def consumi(update, context):
    tipo_consumi = update.message.text
    if tipo_consumi.replace(".", "").isdigit():
        context.user_data["consumi"] = update.message.text
        update.message.reply_text(
            f"Ci siamo quasi, ora ti chiedo a qual'è la tua regione. (es. Lombardia)"
        )
        return REGIONE
    else:
        update.message.reply_text("Per favore, inserisci solo un numero")
        return CONSUMI


def regione(update, context):
    tipo_regione = update.message.text.lower()

    df = pd.read_csv(api_carburanti, skiprows=2, header=None, sep=";")
    regions = set(df[0].str.split(";").str[0].values)
    regioni_dict = {region.lower(): region for region in regions}

    if tipo_regione in regioni_dict:
        context.user_data["regione"] = update.message.text.title()
        risultati = (
            f"Grazie mille!\nQuesti sono i tuoi dati;\n",
            f"Alimentazione: {context.user_data['alimentazione']}",
            f"Consumi: {context.user_data['consumi']}",
            f"Regione: {regioni_dict.get(tipo_regione)}",
        )
        update.message.reply_text("\n".join(risultati))

        data = [
            ("alimentazione", context.user_data["alimentazione"]),
            ("consumi", context.user_data["consumi"]),
            ("regione", regioni_dict.get(tipo_regione)),
        ]

        id_user = update.message.chat_id

        with open(f"data_info/garage_{id_user}.csv", mode="w", newline="") as file:
            writer = csv.writer(file)
            writer.writerows(data)

        return ConversationHandler.END
    else:
        update.message.reply_text("Per favore, inserisci una regione valida")
        return REGIONE


def send_credits(update: Update, context: CallbackContext) -> None:
    update.message.reply_text(
        "*Bot developed by*:\n" "• [Fast0n](https://github.com/fast0n)\n",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )
    return None


def info_car(update: Update, context: CallbackContext) -> int:
    try:
        result_message, result_km = get_km(update.message.chat_id)

        if result_message == "":
            bot.send_message(
                chat_id=update.message.chat_id,
                text="Nessun risultato trovato...\nProva con /aggiungi",
                parse_mode="Markdown",
            )
        else:
            bot.send_photo(
                chat_id=update.message.chat_id,
                photo=open(
                    f"{os.getcwd()}/data_info/{update.message.chat_id}.png", "rb"
                ),
                caption=result_message,
                parse_mode="Markdown",
            )
    except Exception as e:
        logger.info("Nessun dato per %s: %s", update.message.chat_id, e)
        bot.send_message(
            chat_id=update.message.chat_id,
            text="Nessun risultato trovato...\nProva con /aggiungi",
            parse_mode="Markdown",
        )
    return ConversationHandler.END


def conversation_fallback(update: Update, context: CallbackContext) -> int:
    update.message.reply_text(
        "*Qualcosa è andato storto 😕*",
        reply_markup=ReplyKeyboardRemove(),
        parse_mode="Markdown",
    )
    return ConversationHandler.END


@pidfile("/tmp/kmautotracker.pid")
def main():
    print("--- Starting kmautotracker ---")
    os.makedirs("data_info", exist_ok=True)

    updater = Updater(token, use_context=True)
    dispatcher = updater.dispatcher

    start_handler = CommandHandler("start", start)
    credits_handler = CommandHandler("crediti", send_credits)
    info_handler = CommandHandler("info", info_car)

    search_handler = ConversationHandler(
        entry_points=[CommandHandler("aggiungi", start_search)],
        states={
            CHOICE: [MessageHandler(Filters.text & ~Filters.command, choice)],
            SEND_RESULT: [MessageHandler(Filters.text & ~Filters.command, send_result)],
        },
        fallbacks=[MessageHandler(Filters.update, conversation_fallback)],
    )
    garage_search_handler = ConversationHandler(
        entry_points=[CommandHandler("garage", garage_search)],
        states={
            ALIMENTAZIONE: [MessageHandler(Filters.text & ~Filters.command, alimentazione)],
            CONSUMI: [MessageHandler(Filters.text & ~Filters.command, consumi)],
            REGIONE: [MessageHandler(Filters.text & ~Filters.command, regione)],
        },
        fallbacks=[],
    )

    dispatcher.add_handler(garage_search_handler)
    dispatcher.add_handler(info_handler)
    dispatcher.add_handler(start_handler)
    dispatcher.add_handler(search_handler)
    dispatcher.add_handler(credits_handler)

    updater.start_polling()
    updater.idle()


if __name__ == "__main__":
    main()
