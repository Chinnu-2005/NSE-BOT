from PIL import Image

# Open the image
img = Image.open("D:/nse/back12.jpeg")

# Resize the image (2x scale)
new_img = img.resize((img.width * 2, img.height * 2), Image.LANCZOS)

# Save the enlarged image
new_img.save("resized_image1.png")
