from PIL import Image, ImageDraw, ImageFont
import os

def create_test_check(output_path="sample_check.png"):
    # Create a blank white image (simulating a check)
    width, height = 800, 350
    image = Image.new('RGB', (width, height), color='white')
    draw = ImageDraw.Draw(image)

    # Try to load a font, fallback to default if not found
    try:
        # Using a standard font if available, otherwise default
        font_large = ImageFont.truetype("arial.ttf", 30)
        font_medium = ImageFont.truetype("arial.ttf", 20)
        font_small = ImageFont.truetype("arial.ttf", 15)
        # Using a script-like font for handwriting if possible, else default
        # Ideally, we would use a handwriting font, but for basic testing standard is fine
        font_handwriting = ImageFont.truetype("comic.ttf", 25) 
    except IOError:
        font_large = ImageFont.load_default()
        font_medium = ImageFont.load_default()
        font_small = ImageFont.load_default()
        font_handwriting = ImageFont.load_default()

    # Draw check layout elements
    # 1. Payer Info (top left)
    draw.text((30, 30), "John Doe", font=font_medium, fill='black')
    draw.text((30, 55), "123 Maple Street", font=font_small, fill='black')
    draw.text((30, 75), "Springfield, IL 62704", font=font_small, fill='black')

    # 2. Date (top right)
    draw.line((600, 50, 750, 50), fill='black', width=2)
    draw.text((550, 35), "Date", font=font_small, fill='black')
    draw.text((610, 30), "Oct 25, 2023", font=font_handwriting, fill='blue') # Handwriting

    # 3. Pay to the Order of
    draw.text((30, 120), "Pay to the", font=font_medium, fill='black')
    draw.text((30, 145), "Order of", font=font_medium, fill='black')
    draw.line((130, 150, 600, 150), fill='black', width=2)
    draw.text((150, 125), "Jane Smith", font=font_handwriting, fill='black') # Handwriting

    # 4. Amount Box
    draw.rectangle((620, 110, 750, 150), outline='black', width=2)
    draw.text((600, 120), "$", font=font_large, fill='black')
    draw.text((630, 115), "1,250.00", font=font_handwriting, fill='black') # Handwriting

    # 5. Amount in text
    draw.line((30, 200, 750, 200), fill='black', width=2)
    draw.text((50, 175), "One Thousand Two Hundred Fifty and 00/100", font=font_handwriting, fill='black') # Handwriting
    draw.text((760, 180), "Dollars", font=font_small, fill='black')

    # 6. Memo
    draw.text((30, 280), "Memo", font=font_medium, fill='black')
    draw.line((80, 290, 300, 290), fill='black', width=2)
    draw.text((100, 265), "Rent", font=font_handwriting, fill='black') # Handwriting

    # 7. Signature
    draw.line((450, 290, 750, 290), fill='black', width=2)
    draw.text((450, 300), "MP", font=font_small, fill='black')
    draw.text((500, 250), "John Doe", font=font_handwriting, fill='black') # Handwriting

    # 8. MICR line (bottom)
    draw.text((100, 320), "I:123456789 I: 987654321 II' 1001", font=font_large, fill='black')

    image.save(output_path)
    print(f"Test check image saved to {os.path.abspath(output_path)}")

if __name__ == "__main__":
    create_test_check()
