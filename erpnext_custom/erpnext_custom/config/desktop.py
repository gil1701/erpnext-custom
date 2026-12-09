from frappe import _


def get_data():
    return [
        {
            "module_name": "ERPNext Custom",
            "type": "module",
            "label": _("ERPNext Custom"),
            "color": "#5e64ff",
            "icon": "octicon octicon-file-directory",
            "description": _("Extensiones personalizadas para ERPNext"),
        }
    ]