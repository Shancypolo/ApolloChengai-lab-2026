"""Render the folded-paper J icon as a multiresolution macOS icon."""
from PIL import Image, ImageDraw, ImageFilter

art = Image.new("RGBA", (1024, 1024))


def composite(layer, blur, offset):
    """Layer artwork and its blurred shadow onto the app icon canvas."""
    shadow = Image.new("RGBA", art.size, "#302A29")
    mask = layer.getchannel("A").filter(ImageFilter.GaussianBlur(blur))
    shadow.putalpha(mask.point(lambda a: a*.33))
    art.alpha_composite(shadow, (0, offset))
    art.alpha_composite(layer)


base = Image.new("RGBA", art.size)
ImageDraw.Draw(base).rounded_rectangle((100,100,924,924),186,"#899878")
composite(base, 15, 10)
paper = Image.new("RGBA", art.size)
pen = ImageDraw.Draw(paper)
pen.rounded_rectangle((280,245,744,779),48,"#FAF6EE")
pen.polygon([(744,607),(744,780),(571,780)], fill=(0,0,0,0))
pen.polygon([(744,607),(571,779),(604,646)],"#D3C6B7")
pen.polygon([(744,607),(571,779),(616,656)],"#EDE3D8")
ink = "#69795C"
pen.line([(568,365),(568,557)],fill=ink,width=58)
pen.arc((377,448,596,661),0,180,ink,58)
pen.rounded_rectangle((481,351,642,386),12,ink)
composite(paper.rotate(6, Image.Resampling.BICUBIC), 21, 24)
art.save('.build/JNotes.icns')
