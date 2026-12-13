"""Gera o ícone Windows (.ico) do InsightUtil no tema Terminal Dark + Lime."""

from pathlib import Path
from PIL import Image, ImageDraw


def generate_icon(output_path: Path) -> Path:
    size = 256
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Fundo arredondado Terminal Dark
    draw.rounded_rectangle(
        [(12, 12), (244, 244)],
        radius=48,
        fill=(10, 13, 16, 255),
        outline=(132, 204, 22, 220),
        width=8,
    )

    # Moldura de monitor interno
    draw.rounded_rectangle(
        [(44, 52), (212, 168)],
        radius=18,
        fill=(18, 23, 29, 255),
        outline=(56, 70, 88, 255),
        width=6,
    )

    # Linha de telemetria / pulso em verde limão
    pulse = [
        (60, 118),
        (92, 118),
        (108, 84),
        (128, 144),
        (148, 94),
        (164, 118),
        (196, 118),
    ]
    draw.line(pulse, fill=(163, 230, 53, 255), width=11, joint="curve")

    # Ponto de status ativo
    draw.ellipse([(186, 66), (200, 80)], fill=(163, 230, 53, 255))

    # Base do monitor
    draw.line([(128, 168), (128, 198)], fill=(148, 163, 184, 255), width=12)
    draw.rounded_rectangle(
        [(84, 194), (172, 208)],
        radius=7,
        fill=(163, 230, 53, 255),
    )

    output_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(
        output_path,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    return output_path


if __name__ == "__main__":
    dest = Path(__file__).resolve().parent / "assets" / "insightutil.ico"
    generate_icon(dest)
    print(f"Icon generated: {dest}")
