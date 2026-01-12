import wave
import math
import random
import struct

# Konfigurasi Audio
FRAMERATE = 44100

def save_wav(filename, data):
    # Menyimpan data audio ke file .wav
    with wave.open(filename, 'w') as f:
        f.setnchannels(1) # Mono
        f.setsampwidth(2) # 2 bytes (16 bit)
        f.setframerate(FRAMERATE)
        f.writeframes(data)
    print(f"✅ Berhasil membuat: {filename}")

def generate_tone(frequency, duration_sec, volume=0.5):
    # Membuat nada murni (Sine Wave)
    n_samples = int(FRAMERATE * duration_sec)
    data = bytearray()
    for i in range(n_samples):
        t = float(i) / FRAMERATE
        # Rumus gelombang sinus
        value = math.sin(2.0 * math.pi * frequency * t)
        
        # Envelope (Fade out agar tidak 'klik')
        envelope = 1.0
        if i > n_samples - 1000:
            envelope = (n_samples - i) / 1000.0
            
        sample = int(value * 32767.0 * volume * envelope)
        data.extend(struct.pack('<h', sample))
    return data

def generate_noise(duration_sec, volume=0.5):
    # Membuat suara kresek/ledakan (White Noise)
    n_samples = int(FRAMERATE * duration_sec)
    data = bytearray()
    for i in range(n_samples):
        # Random value
        value = random.uniform(-1, 1)
        # Decay (makin lama makin pelan)
        decay = 1.0 - (i / n_samples)
        sample = int(value * 32767.0 * volume * decay)
        data.extend(struct.pack('<h', sample))
    return data

def generate_jump_tone():
    # Suara 'Eat' (Nada naik cepat)
    data = bytearray()
    n_samples = int(FRAMERATE * 0.15)
    for i in range(n_samples):
        t = i / n_samples
        freq = 400 + (t * 600) # Naik dari 400Hz ke 1000Hz
        value = math.sin(2.0 * math.pi * freq * (i / FRAMERATE))
        sample = int(value * 32767.0 * 0.5)
        data.extend(struct.pack('<h', sample))
    return data

def generate_music_loop():
    # Membuat musik BGM sederhana (Arpeggio)
    notes = [261.63, 329.63, 392.00, 523.25] # C Major (C, E, G, C)
    data = bytearray()
    
    # Ulangi pola nada biar agak panjang
    for _ in range(4): 
        for note in notes:
            data.extend(generate_tone(note, 0.2, 0.3))
        for note in reversed(notes):
            data.extend(generate_tone(note, 0.2, 0.3))
            
    return data

if __name__ == '__main__':
    print("⏳ Sedang men-generate aset suara 8-bit...")
    
    # 1. Suara Makan (High Pitch Jump)
    save_wav("eat.wav", generate_jump_tone())
    
    # 2. Suara Crash (Noise)
    save_wav("crash.wav", generate_noise(0.5, 0.6))
    
    # 3. Suara Powerup (Nada tinggi panjang)
    save_wav("powerup.wav", generate_tone(880, 0.4, 0.5) + generate_tone(1100, 0.4, 0.5))
    
    # 4. Musik Background (Looping melody)
    # Kita simpan sebagai .wav saja (Pygame bisa putar .wav sebagai musik)
    save_wav("bgm.wav", generate_music_loop())
    
    print("\n🎉 SELESAI! Semua file audio siap dipakai.")