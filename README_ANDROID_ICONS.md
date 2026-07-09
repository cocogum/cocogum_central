# Generación de Íconos Android (COCOGUM)

Este proyecto no contiene el código de la app Android, pero sí los **recursos oficiales** de marca bajo `static/images/logos/`. Para evitar logos recortados o con texto ilegible en Google Play, incluimos un script que genera correctamente el set de íconos Android (legacy + adaptive) a partir de los logos oficiales.

## Requisitos

- Python 3.10+
- Pillow (`pip install Pillow`)

## Comando rápido

```bash
python scripts/generate_android_icons.py \
  --source static/images/logos/logococogum.webp \
  --out static/images/logos/android \
  --bg-color "#FFFFFF" \
  --padding 0.16
```

Esto generará:

```
static/images/logos/android/
  mipmap-ldpi/ic_launcher.png      (36x36)
  mipmap-mdpi/ic_launcher.png      (48x48)
  mipmap-hdpi/ic_launcher.png      (72x72)
  mipmap-xhdpi/ic_launcher.png     (96x96)
  mipmap-xxhdpi/ic_launcher.png    (144x144)
  mipmap-xxxhdpi/ic_launcher.png   (192x192)
  adaptive/foreground.png          (432x432)
  adaptive/background.png          (432x432)
  play-store/ic_play_store_1024.png (1024x1024)
```

## Recomendaciones

- Usar `logococogum.webp` o `LOGO60.fw.webp` como fuente. Ambos tienen buen contraste sin textos finos.
- Mantener `--padding` entre 0.14 y 0.2 para evitar recortes en versiones antiguas.
- Elegir `--bg-color` de acuerdo al brand book (blanco `#FFFFFF` o fondo sólido de contraste).
- Para Google Play Console, subir `play-store/ic_play_store_1024.png` (sin esquinas redondeadas).

## Integración en Proyecto Android

1. Copiar carpetas `mipmap-*` a `app/src/main/res/` de la app.
2. Para adaptive icons (Android 8+):
   - Crear en `app/src/main/res/mipmap-anydpi-v26/` los XML:

`ic_launcher.xml`
```xml
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@mipmap/ic_launcher_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
```

`ic_launcher_round.xml`
```xml
<?xml version="1.0" encoding="utf-8"?>
<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">
    <background android:drawable="@mipmap/ic_launcher_background" />
    <foreground android:drawable="@mipmap/ic_launcher_foreground" />
</adaptive-icon>
```

3. Colocar `adaptive/background.png` como `mipmap/ic_launcher_background.png` y `adaptive/foreground.png` como `mipmap/ic_launcher_foreground.png` (o ajustar nombres en los XML).
4. En `AndroidManifest.xml`, verificar:
```xml
<application
    android:icon="@mipmap/ic_launcher"
    android:roundIcon="@mipmap/ic_launcher_round"
    ... />
```

## PWA / Web (opcional)

Para los íconos web (favicon, apple-touch), se pueden usar los ya existentes en `static/images/logos/icon-logo/`. Si quieres un `manifest.json` PWA con los íconos oficiales, dime y lo agrego (con rutas a los PNG generados de 192x192 y 512x512).

---
Si me compartes el módulo Android o confirmas dónde consumirán los íconos, dejo aplicado el reemplazo y probado con `adb install`/`bundletool`.