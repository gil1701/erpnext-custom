# ERPNext Custom

Aplicación personalizada de Frappe para extender ERPNext sin modificar los
archivos del núcleo. Aquí puedes añadir hooks, DocTypes, informes y lógica de
negocio propia.

## Requisitos

- Un entorno Bench con Frappe y ERPNext instalados.
- Acceso al directorio `apps` de ese Bench.

## Instalación

Coloca este proyecto como `apps/erpnext_custom` dentro de tu Bench. Desde el
directorio del Bench, ejecuta:

```bash
bench setup requirements
bench --site <tu-sitio> install-app erpnext_custom
bench --site <tu-sitio> migrate
```

Reemplaza `<tu-sitio>` por el nombre del sitio configurado en Bench. En un
entorno de desarrollo, inicia o reinicia Bench después de instalar la app.

## Personalización

- Registra eventos de documentos y otros hooks en `erpnext_custom/hooks.py`.
- Añade DocTypes y código de servidor bajo el paquete `erpnext_custom`.
- Mantén las personalizaciones en esta app para que sean versionables y no se
  pierdan al actualizar Frappe o ERPNext.

Esta base no aplica cambios funcionales a documentos de ERPNext por defecto;
las reglas de negocio concretas deben definirse según las necesidades del sitio.