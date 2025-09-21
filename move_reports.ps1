$ErrorActionPreference = 'Stop'
$files = @(
  'metrics_images.json','reporte_imagenes.csv','reporte_imagenes.json',
  'reporte_imagenes_apply1.csv','reporte_imagenes_apply1.json',
  'reporte_imagenes_baraya.csv','reporte_imagenes_baraya.json',
  'reporte_imagenes_metrics.csv','reporte_imagenes_metrics.json',
  'resultado.html','slug_enforce_report.csv'
)
$dest = 'packages/cocogum_geo/reports'
if(!(Test-Path $dest)){ New-Item -ItemType Directory -Path $dest | Out-Null }
foreach($f in $files){ if(Test-Path $f){ Move-Item -Path $f -Destination $dest -Force } }
if(Test-Path 'geo'){ Remove-Item 'geo' -Recurse -Force }
Write-Host 'Reportes movidos y carpeta geo eliminada (si existía).'
