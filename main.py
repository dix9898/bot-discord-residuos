import os
import random
import discord
from discord.ext import commands
import requests
import os
import random
import discord
from discord.ext import commands
import requests
import numpy as np
from PIL import Image, ImageOps
import tf_keras as keras

description = "Bot combinado con comandos, gestión de eventos y clasificación de residuos."
intents = discord.Intents.default()
intents.members = True
intents.message_content = True

bot = commands.Bot(command_prefix='?', description=description, intents=intents)

# --- CARGA DEL MODELO ---
MODEL_PATH = "keras_model.h5"
LABELS_PATH = "labels.txt"

model = keras.models.load_model(MODEL_PATH, compile=False)

with open(LABELS_PATH, "r", encoding="utf-8") as f:
    class_names = [line.strip() for line in f.readlines()]

# Carpetas de destino para la clasificación
CARPETAS_CLASIFICACION = {
    "carton": "carton",
    "organico": "basura organica",
    "plastico": "plasticos"
}

# Creación de carpetas si no existen
for carpeta in CARPETAS_CLASIFICACION.values():
    os.makedirs(carpeta, exist_ok=True)


def clasificar_imagen(image_path: str):
    """Procesa la imagen y predice la clase con el modelo de Teachable Machine."""
    data = np.ndarray(shape=(1, 224, 224, 3), dtype=np.float32)
    image = Image.open(image_path).convert("RGB")
    
    # Redimensiona la imagen a 224x224 (estándar de Teachable Machine)
    size = (224, 224)
    image = ImageOps.fit(image, size, Image.Resampling.LANCZOS)
    
    image_array = np.asarray(image)
    # Normalización de la imagen
    normalized_image_array = (image_array.astype(np.float32) / 127.5) - 1
    data[0] = normalized_image_array
    
    prediction = model.predict(data)
    index = np.argmax(prediction)
    class_name = class_names[index]
    confidence_score = prediction[0][index]
    
    return class_name, confidence_score


@bot.event
async def on_ready():
    print(f'Conectado como {bot.user} (ID: {bot.user.id})')
    print('------')


@bot.event
async def on_message(message):
    if message.author == bot.user:
        return

    if message.content.startswith('!deleteme'):
        await message.channel.send('Me borraré ahora...')
        await message.delete()
        await message.channel.send('Adiós en 3 segundos...', delete_after=3.0)

    await bot.process_commands(message)


@bot.event
async def on_message_delete(message):
    msg = f'{message.author} ha eliminado el mensaje: {message.content}'
    await message.channel.send(msg)


# --- COMANDOS ---

@bot.command()
async def add(ctx, left: int, right: int):
    """Suma dos números."""
    await ctx.send(left + right)


@bot.command()
async def roll(ctx, dice: str):
    """Lanza un dado en formato NdN."""
    try:
        rolls, limit = map(int, dice.split('d'))
    except Exception:
        await ctx.send('¡El formato debe ser NdN (ejemplo: 1d6)!')
        return
    result = ', '.join(str(random.randint(1, limit)) for r in range(rolls))
    await ctx.send(result)


@bot.command()
async def choose(ctx, *choices: str):
    """Elige entre varias opciones."""
    await ctx.send(random.choice(choices))


@bot.command()
async def joined(ctx, member: discord.Member):
    """Muestra cuándo se unió un miembro."""
    if member.joined_at is None:
        await ctx.send(f'{member} no tiene fecha de ingreso.')
    else:
        await ctx.send(f'{member} se unió el {discord.utils.format_dt(member.joined_at)}')


@bot.command()
async def mem(ctx):
    """Envía una imagen local desde la carpeta 'images'."""
    if os.path.exists("images"):
        list_files = os.listdir("images")
        if list_files:
            img_name = random.choice(list_files)
            with open(f'images/{img_name}', 'rb') as f:
                picture = discord.File(f)
                await ctx.send(file=picture)
        else:
            await ctx.send("La carpeta 'images' está vacía.")
    else:
        await ctx.send("No se encontró la carpeta 'images'.")


def get_duck_image_url():    
    url = 'https://random-d.uk/api/random'
    res = requests.get(url)
    data = res.json()
    return data['url']


@bot.command()
async def duck(ctx):
    """Envía una imagen aleatoria de un pato."""
    image_url = get_duck_image_url()
    await ctx.send(image_url)


@bot.command()
async def clasificar(ctx):
    """Descarga la imagen adjunta, la clasifica e indica la carpeta de guardado."""
    if ctx.message.attachments:
        formatos_permitidos = (".png", ".jpg", ".jpeg", ".gif", ".webp", ".bmp")

        for attachment in ctx.message.attachments:
            if attachment.filename.lower().endswith(formatos_permitidos):
                temp_path = f"temp_{attachment.filename}"
                await attachment.save(temp_path)

                # Predicción del modelo
                clase_detectada, confianza = clasificar_imagen(temp_path)
                clase_clean = clase_detectada.split()[-1].lower()  # Limpia índices como "0 carton"

                # Asignación de carpeta de destino
                carpeta_destino = "otros"
                for clave, ruta in CARPETAS_CLASIFICACION.items():
                    if clave in clase_clean:
                        carpeta_destino = ruta
                        break

                ruta_final = os.path.join(carpeta_destino, attachment.filename)
                os.replace(temp_path, ruta_final)

                confianza_porcentaje = round(confianza * 100, 2)
                await ctx.send(
                    f"**Resultado:** {clase_detectada} ({confianza_porcentaje}% de certeza).\n"
                    f"Imagen guardada en la carpeta: `{carpeta_destino}`"
                )
            else:
                await ctx.send(f"El archivo {attachment.filename} fue ignorado. Solo se admiten imágenes.")
    else:
        await ctx.send("Por favor, adjunta una imagen junto al comando.")


bot.run("MTQ4NDY0MTA1NDA3MzU1MzA4OA.GMRXSP.HOW1x1_zjhuGSanVgh4M0EIU7S5BFYlpWwzyMU")