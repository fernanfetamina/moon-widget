# 🌙 Moon Widget para Conky

Widget de escritorio para Linux (probado en Fedora + GNOME/Wayland) que muestra
en tiempo real:

- Fase lunar actual (con un ícono generado dinámicamente, no un emoji genérico)
- Porcentaje de iluminación
- Signo zodiacal y grado en el que se encuentra la Luna en este momento
- Fecha y signo zodiacal de la próxima Luna llena

Todo se calcula **sin conexión a internet ni APIs externas** — el script usa
fórmulas astronómicas de baja precisión (basadas en Meeus, *Astronomical
Algorithms*) para derivar la posición del Sol y la Luna a partir de la fecha.

![Captura del widget](screenshots/widget.png)

## Cómo funciona

1. `moon_widget.py` calcula la posición de la Luna y el Sol para el momento
   actual (día juliano → longitud eclíptica aproximada de ambos cuerpos).
2. Con la diferencia angular entre ambos (la "elongación") deriva la fase,
   el % de iluminación y el signo zodiacal (cada 30° de longitud = un signo).
3. El mismo script también genera un PNG (`moon_icon.png`) con la forma real
   de luz/sombra de la Luna, usando un modelo simple de iluminación esférica
   (compara la normal de cada punto visible del disco lunar contra la
   dirección del Sol).
4. Conky ejecuta el script cada hora (`update_interval`) y arma el panel con
   un fondo redondeado semitransparente (`moon_bg.png`) + el ícono + el texto.

La precisión es de unos pocos grados — suficiente para un widget de
escritorio, no para uso astronómico profesional. Comparado contra datos
reales, la fase, el % de iluminación y la fecha/signo de la próxima luna
llena coinciden con muy poco margen de error.

## Requisitos

- Fedora Linux (o cualquier distro) con **Conky** instalado:
  ```bash
  sudo dnf install conky
  ```
- Python 3 con **numpy** y **Pillow**:
  ```bash
  sudo dnf install python3-numpy python3-pillow
  ```
- Fuentes con cobertura de símbolos astrológicos/geométricos (vienen
  preinstaladas en Fedora normalmente, si no):
  ```bash
  sudo dnf install google-noto-sans-symbols-fonts google-noto-sans-symbols2-fonts
  ```

> **Nota:** el `.conkyrc` de este repo usa las fuentes `DejaVu Sans`,
> `Adwaita Mono` y `STIX Two Math`. Si algún símbolo no se ve, correr
> `fc-match -f "%{family}\n" :charset=<código_unicode>` para encontrar qué
> fuente de tu sistema realmente tiene ese glifo, y ajustar el `font =` en
> `conky/moon.conkyrc`.

## Instalación

```bash
git clone <URL-de-este-repo>
cd moon-widget

mkdir -p ~/.config/conky
cp moon_widget.py ~/.config/conky/
cp conky/moon.conkyrc conky/moon_bg.png ~/.config/conky/
chmod +x ~/.config/conky/moon_widget.py

# Probar que arranca:
conky -c ~/.config/conky/moon.conkyrc
```

⚠️ Importante: el `.conkyrc` tiene **rutas absolutas hardcodeadas**
(`/home/<tu_usuario>/.config/conky/...`) porque Conky no resuelve bien
variables de entorno dentro de `${image ...}`. Después de clonar, reemplazá
`fernanda` por tu nombre de usuario en `conky/moon.conkyrc`:

```bash
sed -i "s/fernanda/$USER/g" ~/.config/conky/moon.conkyrc
```

### Arranque automático al iniciar sesión

```bash
mkdir -p ~/.config/autostart
sed "s/fernanda/$USER/g" autostart/moon-widget.desktop > ~/.config/autostart/moon-widget.desktop
```

## Personalización

Todo lo visual se ajusta en `conky/moon.conkyrc`:

| Qué querés cambiar | Dónde |
|---|---|
| Posición en pantalla | `alignment`, `gap_x`, `gap_y` |
| Tamaño del panel | `minimum_width/height` + regenerar `moon_bg.png` al mismo tamaño |
| Opacidad / color de fondo | Regenerar `moon_bg.png` (ver script de generación más abajo) |
| Colores del texto | Los `${color RRGGBB}` en `conky.text` |
| Cada cuánto se actualiza | `update_interval` y el número en cada `${execpi N ...}` (tienen que coincidir) |

Para regenerar `moon_bg.png` con otro tamaño/color/opacidad:

```python
from PIL import Image, ImageDraw
W, H, RADIUS, SCALE = 380, 185, 18, 4
img = Image.new("RGBA", (W*SCALE, H*SCALE), (0,0,0,0))
d = ImageDraw.Draw(img)
d.rounded_rectangle([0,0,W*SCALE-1,H*SCALE-1], radius=RADIUS*SCALE,
                     fill=(28,28,38,190), outline=(150,150,170,110), width=2*SCALE)
img.resize((W,H), Image.LANCZOS).save("moon_bg.png")
```

## Modos del script

```bash
python3 moon_widget.py                 # caja ASCII para terminal
python3 moon_widget.py --plain         # una sola línea, para barras de estado
python3 moon_widget.py --conky         # texto plano multilínea, sin bordes
python3 moon_widget.py --field <campo> # imprime un solo dato (fase, iluminacion,
                                        # signo, grado_signo, proxima_llena,
                                        # signo_llena, grado_llena, etc.)
python3 moon_widget.py --icono ruta.png [tamaño]  # genera el ícono de fase actual
```

## Licencia

MIT — ver [LICENSE](LICENSE).
