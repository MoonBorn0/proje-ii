import os
from PIL import Image, ImageDraw

def create_ship(filename, length, is_mine=False):
    width = 35
    height = 35 * length
    img = Image.new("RGBA", (width, height), (255, 255, 255, 0))
    draw = ImageDraw.Draw(img)
    
    margin_x = 5
    margin_y = 5
    bbox = [margin_x, margin_y, width - margin_x, height - margin_y]
    
    if is_mine:
        # Mayın gemisi için özel çizim (2 yuvarlak mayın)
        for i in range(2):
            cy = 35 * i + 17
            draw.ellipse([margin_x+2, cy-10, width-margin_x-2, cy+10], fill="#e74c3c", outline="#c0392b", width=2)
            # Mayın dikenleri (basit çizgiler)
            draw.line([width//2, cy-14, width//2, cy+14], fill="#c0392b", width=2)
            draw.line([margin_x-2, cy, width-margin_x+2, cy], fill="#c0392b", width=2)
            # Merkez
            draw.ellipse([margin_x+8, cy-4, width-margin_x-8, cy+4], fill="#c0392b")
            
        # Zincir
        draw.line([width//2, 27, width//2, 43], fill="#7f8c8d", width=2)
    else:
        # Gemi gövdesi (Beyazımsı gri, siyah ince viền)
        draw.rounded_rectangle(bbox, radius=12, fill="#ffffff", outline="#2c3e50", width=2)
        
        # İç detaylar
        # Köprü (Orta Kısım)
        bridge_y = height // 2 - 12
        bridge_h = 24
        draw.rectangle([margin_x + 4, bridge_y, width - margin_x - 4, bridge_y + bridge_h], fill="#bdc3c7", outline="#2c3e50", width=1)
        
        # Uçak gemisi ise pist çizgisi
        if length == 5:
            draw.line([width//2, margin_y + 15, width//2, height - margin_y - 15], fill="#7f8c8d", width=2)
            
        # Kruvazör veya Fırkateyn ise Top (Turret)
        if length >= 3 and length != 5:
            # Ön Top
            draw.ellipse([width//2 - 5, margin_y + 8, width//2 + 5, margin_y + 18], fill="#95a5a6", outline="#2c3e50")
            draw.line([width//2, margin_y + 2, width//2, margin_y + 8], fill="#2c3e50", width=2)
            
        if length >= 4:
            # Arka Top
            draw.ellipse([width//2 - 5, height - margin_y - 18, width//2 + 5, height - margin_y - 8], fill="#95a5a6", outline="#2c3e50")
            draw.line([width//2, height - margin_y - 8, width//2, height - margin_y - 2], fill="#2c3e50", width=2)
            
    # Kaydet
    os.makedirs("assets", exist_ok=True)
    img.save(os.path.join("assets", filename))

if __name__ == "__main__":
    create_ship("carrier.png", 5)
    create_ship("cruiser.png", 4)
    create_ship("submarine.png", 3)
    create_ship("frigate.png", 3)
    create_ship("mine.png", 2, is_mine=True)
    print("Assets generated.")
