from PIL import Image, ImageDraw, ImageFont
from datetime import datetime
import matplotlib.pyplot as plt
import os
import requests
from io import StringIO
import csv
from config import api_carburanti

plt.set_loglevel("WARNING")

def prezzo_medio(regione, tipologia):
    try:
        response = requests.get(api_carburanti, timeout=30)
        response.raise_for_status()
    except requests.exceptions.RequestException as e:
        print(f"Errore nella richiesta: {e}")
        return 0

    csv_data = StringIO(response.text)
    csv_reader = csv.reader(csv_data, delimiter=";")

    erogazione = "SERVITO" if "GPL" in tipologia or "Metano" in tipologia else "SELF"

    target_params = [regione, tipologia, erogazione]
    found_row = next((row for row in csv_reader if all(param in row for param in target_params)), None)

    return found_row[3] if found_row else 0

def get_text_dimensions(text_string, font):
    text_width = font.getmask(text_string).getbbox()[2]
    return int(text_width)

def leggi_garage(id_user):
    """Legge i dati del garage (/garage). Restituisce {} se l'utente non li ha ancora inseriti."""
    data = {}
    garage_path = f'data_info/garage_{id_user}.csv'
    if not os.path.isfile(garage_path):
        return data
    with open(garage_path, newline='') as csvfile:
        for row in csv.reader(csvfile, delimiter=','):
            if len(row) >= 2:
                data[row[0]] = row[1]
    return data


def spesa_mensile(id_user, km_mensili):
    """Stima la spesa mensile; '-' se mancano i dati del garage o il prezzo."""
    data = leggi_garage(id_user)
    try:
        consumi = float(data['consumi'])
        prezzo = float(str(prezzo_medio(data['regione'], data['alimentazione'])).replace(',', '.'))
        km = int(km_mensili.replace(".", ""))
    except (KeyError, ValueError):
        return "-"
    if consumi <= 0 or prezzo <= 0:
        return "-"
    return str(int(km / consumi * prezzo))


def make_bg(id_user, text1, text2, text3, text4):
    
    background = "img/template.png"
    font = ImageFont.truetype(str("font/font-regular.ttf"), 68)
    font1 = ImageFont.truetype(str("font/font-bold.ttf"), 68)
    font2 = ImageFont.truetype(str("font/font-bold.ttf"), 50)
    font3 = ImageFont.truetype(str("font/font-bold.ttf"), 100)

    backgroundsave = f"{id_user}.png"
    
    background_image = Image.open(background, "r")
    draw = ImageDraw.Draw(background_image)

    draw.text((340, 130), "Riepilogo", (255, 255, 255), font=font3)
    draw.text((65, 900), "Totali", (16, 124, 206), font=font)
    draw.text((625, 900), "Mensili", (16, 124, 206), font=font)
    draw.text((65, 1290), "Media Mensile", (16, 124, 206), font=font)
    draw.text((625, 1290), "Giornalieri", (16, 124, 206), font=font)
    draw.text((65, 1680), "Tracciati", (16, 124, 206), font=font)
    draw.text((625, 1680), "Spesa Mensile", (16, 124, 206), font=font)

    data_oggi = datetime.now().strftime("%d-%m-%Y")
    draw.text((360, 2300), f"Report: {data_oggi}", (255, 255, 255), font=font2)

    draw.text((75, 1050), text1, (255, 255, 255), font=font1)
    draw.text((75 + get_text_dimensions(text1, font1), 1050 + 18), " KM", (255, 255, 255), font=font2)

    draw.text((635, 1050), text2, (255, 255, 255), font=font1)
    draw.text((635 + get_text_dimensions(text2, font1), 1050 + 18), " KM", (255, 255, 255), font=font2)

    draw.text((75, 1440), text3, (255, 255, 255), font=font1)
    draw.text((75 + get_text_dimensions(text3, font1), 1440 + 18), " KM", (255, 255, 255), font=font2)

    text5 = str(int(int(text3.replace(".", "")) / 30))
    draw.text((635, 1440), text5, (255, 255, 255), font=font1)
    draw.text((635 + get_text_dimensions(text5, font1), 1440 + 18), " KM", (255, 255, 255), font=font2)

    draw.text((75, 1830), text4, (255, 255, 255), font=font1)
    draw.text((75 + get_text_dimensions(text4, font1), 1830 + 18), " KM", (255, 255, 255), font=font2)

    text6 = spesa_mensile(id_user, text2)
    draw.text((635, 1830), text6, (255, 255, 255), font=font1)
    draw.text((635 + get_text_dimensions(text6, font1), 1830 + 18), " €", (255, 255, 255), font=font2)

    im2 = Image.open(graph_path(id_user))
    background_image.paste(im2, (200, 250), im2.convert("RGBA"))
    background_image.save(f"{os.getcwd()}/data_info/{backgroundsave}")

def graph_path(id_user):
    return f"{os.getcwd()}/data_info/graph_{id_user}.png"


def make_graph(array, array2, id_user):
    plt.rcParams["axes.facecolor"] = "#262626"
    plt.rcParams["axes.axisbelow"] = True
    plt.style.use("dark_background")
    fig, ax = plt.subplots(nrows=1, ncols=1)

    array3 = []

    for i in range(len(array)):
        anno, mese = array[i].split("-")[0], array[i].split("-")[1]
        array3.append(f'{mese}/{anno[-2:]} ')

    ax.bar(array3[-5:], array2[-5:], color="#107cce", edgecolor="#195786")
    ax.set_ylim(array2[0] - 1000, array2[-1] + 1000)
    plt.grid(True, axis="y")
    ax.spines.right.set_visible(False)
    ax.spines.top.set_visible(False)
    ax.spines.bottom.set_visible(False)
    ax.spines.left.set_visible(False)

    fig.savefig(graph_path(id_user), transparent=True, dpi=120)
    # Senza close le figure restano in memoria per tutta la vita del bot
    plt.close(fig)
    plt.close(fig)