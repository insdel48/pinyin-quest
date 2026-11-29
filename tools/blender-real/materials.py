"""Material families and a shared baked palette for guardian sculpts."""
from common import TextureAtlas


GLOW = ("glow", (.58,.203,1), .3,.18,"glow",3.25)
BRONZE = [
    ("Foundry bronze", (.242,.217,.188), .69,.52,"metal",0),
    ("Dark cast seams", (.177,.270,.207), .81,.27,"metal",0),
    ("Verdigris repoussé", (.219,.340,.281), .78,.36,"metal",0),
    ("Burnished edges", (.574,.373,.187), .31,.91,"leather",0),
    ("Old gilding", (.446,.347,.226), .49,.69,"bronze",0),
    ("Mane bronze", (.329,.246,.165), .59,.60,"metal",0),
    ("Horn and talons", (.555,.410,.252), .49,.73,"leather",0),
    ("Oxidized claw", (.223,.191,.163), .66,.48,"metal",0),
    ("Mouth interior", (.080,.044,.058), .81,.14,"leather",0),
    GLOW,
    ("Dulled metal", (.262,.272,.222), .57,.71,"bronze",0),
    ("Burnished muzzle", (.321,.27,.22), .60,.53,"leather",0),
]


# Base, polish and stain are sRGB. Stains settle in cavities during the sculpt bake.
FAMILIES = {
    "jade": ((.215,.377,.315), (.493,.639,.453), (.121,.227,.186), .37, .10),
    "granite": ((.56,.54,.51), (.78,.75,.69), (.34,.32,.29), .72, .02),
    "ceramic": ((.175,.138,.138), (.41,.244,.191), (.32,.154,.110), .68, .10),
    "sandstone": ((.56,.385,.242), (.77,.584,.367), (.35,.227,.143), .83, .01),
    "bronze": ((.237,.219,.204), (.434,.362,.283), (.240,.334,.288), .67, .52),
}

STONE = [
    ("Granite", (.58,.56,.52), .75,.03,"granite",0),
    ("Ivory granite", (.71,.68,.61), .65,.03,"granite",0),
    ("Dark granite", (.36,.34,.32), .78,.04,"granite",0),
    ("Celadon jade", (.235,.441,.35), .40,.15,"jade",0),
    ("Jade seam", (.12,.25,.23), .52,.13,"jade",0),
    ("Worn jade rim", (.51,.60,.415), .43,.16,"jade",0),
    ("Jade inlay", (.40,.54,.385), .45,.13,"jade",0),
    ("Old gilding", (.49,.34,.18), .52,.76,"bronze",0),
    ("Mouth interior", (.125,.085,.092), .80,.03,"leather",0),
    GLOW,
]

CERAMIC = [
    ("Kiln black", (.176,.151,.155), .68,.09,"ceramic",0),
    ("Iron slip", (.329,.165,.118), .69,.09,"ceramic",0),
    ("Sooted vermilion", (.45,.202,.136), .61,.11,"ceramic",0),
    ("Fire clay", (.54,.255,.163), .57,.09,"ceramic",0),
    ("Red clay rim", (.67,.337,.21), .50,.10,"ceramic",0),
    ("Carved clay seam", (.224,.107,.088), .78,.08,"ceramic",0),
    ("Dark gold bronze", (.412,.289,.151), .60,.68,"bronze",0),
    ("Rubbed bronze", (.587,.399,.188), .45,.78,"metal",0),
    ("Mouth interior", (.106,.061,.069), .81,.10,"leather",0),
    GLOW,
]


def guardian_palette(name, family, *, size=1024, details=(), customize=None):
    """Choose a material family and append custom atlas swatches when needed."""
    stock = {"bronze": BRONZE, "granite": STONE, "ceramic": CERAMIC}
    if family in stock:
        swatches = stock[family]
    else:
        base, polished, stain, rough, metal = FAMILIES[family]
        swatches = [(label, tint, rough, metal, family, 0)
                    for label, tint in (("Body", base), ("Polished", polished), ("Recess", stain))]
        swatches.append(GLOW)
    return TextureAtlas(name, [*swatches, *details], size=size, customize=customize)
