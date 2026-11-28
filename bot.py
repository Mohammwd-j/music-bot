import os
import discord
from flask import Flask
from threading import Thread
import yt_dlp

# --- سيرفر الويب لإبقاء البوت حياً ---
app = Flask('')

@app.route('/')
def home():
    return "Music Bot is alive 24/7!"

def run():
    app.run(host='0.0.0.0', port=8080)

def keep_alive():
    t = Thread(target=run)
    t.start()

# --- إعدادات البوت ---
intents = discord.Intents.default()
intents.message_content = True
intents.members = True
client = discord.Client(intents=intents)

YDL_OPTIONS = {'format': 'bestaudio/best', 'noplaylist': 'True', 'default_search': 'ytsearch'}
FFMPEG_OPTIONS = {'before_options': '-reconnect 1 -reconnect_streamed 1 -reconnect_delay_max 5', 'options': '-vn'}

current_volume = 0.5

# ضع هنا آي دي (ID) الروم الصوتية الثابتة
VOICE_CHANNEL_ID = 1575608369182416946  # استبدله بالـ ID الصحيح للغرفة

@client.event
async def on_ready():
    print(f'تم تسجيل دخول بوت الأغاني بنجاح باسم: {client.user}')
    
    # محاولة دخول الروم الصوتية فور التشغيل
    try:
        channel = client.get_channel(VOICE_CHANNEL_ID)
        if channel:
            await channel.connect()
            print(f'تم الدخول بنجاح إلى الغرفة: {channel.name}')
    except Exception as e:
        print(f'ملاحظة: لم يتمكن من الدخول التلقائي فوراً (سيتم الدخول عند أول أمر): {e}')

@client.event
async def on_message(message):
    global current_volume

    if message.author == client.user:
        return

    content = message.content.strip()

    # أمر إجبار البوت على الدخول للغرفة الثابتة يدوياً لو لم يدخل تلقائياً: join
    if content == 'join':
        target_channel = client.get_channel(VOICE_CHANNEL_ID)
        if not target_channel:
            await message.channel.send('❌ الآي دي الخاص بالروم غير صحيح في الكود!')
            return
        
        voice_client = message.guild.voice_client
        if voice_client is None:
            await target_channel.connect()
            await message.channel.send('✅ دخلت إلى الغرفة الصوتية بنجاح!')
        else:
            await voice_client.move_to(target_channel)
            await message.channel.send('✅ أنا موجود بالفعل أو انتقلت للغرفة!')
        return

    if content.startswith('p '):
        song_name = content[2:].strip()
        if not song_name:
            await message.channel.send('⚠️ اكتب اسم الأغنية بعد حرف p، مثال: `p 505`')
            return

        target_channel = client.get_channel(VOICE_CHANNEL_ID)
        if not target_channel:
            await message.channel.send('❌ لم يتم العثور على الروم الصوتية!')
            return

        voice_client = message.guild.voice_client

        if voice_client is None:
            voice_client = await target_channel.connect()
        elif voice_client.channel != target_channel:
            await voice_client.move_to(target_channel)

        if voice_client.is_playing():
            voice_client.stop()

        msg = await message.channel.send(f'🔍 جاري البحث عن: **{song_name}** ...')

        try:
            with yt_dlp.YoutubeDL(YDL_OPTIONS) as ydl:
                info = ydl.extract_info(f"ytsearch:{song_name}", download=False)['entries'][0]
                url = info['url']
                title = info['title']

            source = discord.FFmpegPCMAudio(url, **FFMPEG_OPTIONS)
            transformed_source = discord.PCMVolumeTransformer(source, volume=current_volume)
            voice_client.play(transformed_source)
            
            await msg.edit(content=f'🎶 يشتغل الآن: **{title}**\n🔊 مستوى الصوت: `{int(current_volume * 100)}%`')
        except Exception as e:
            await msg.edit(content=f'❌ حدث خطأ أثناء تشغيل الأغنية.')
            print(e)

keep_alive()
client.run(os.environ.get('TOKEN'))