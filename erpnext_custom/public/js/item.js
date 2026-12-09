const STOCK_UPDATE_EVENT = "erpnext_custom_stock_qty_updated";

function refresh_available_qty(frm, item_code) {
    frappe.call({
        method: "erpnext_custom.stock.get_item_available_qty",
        args: { item_code: item_code },
    }).then((response) => {
        if (frm.doc.name !== item_code || response.message == null) {
            return;
        }

        frm.doc.custom_available_qty = response.message;
        frm.refresh_field("custom_available_qty");
    });
}

if (!frappe.erpnext_custom_stock_qty_listener) {
    frappe.realtime.on(STOCK_UPDATE_EVENT, (data) => {
        const frm = cur_frm;
        if (
            !frm ||
            frm.doctype !== "Item" ||
            !data ||
            !data.item_codes ||
            data.item_codes.indexOf(frm.doc.name) === -1
        ) {
            return;
        }

        refresh_available_qty(frm, frm.doc.name);
    });
    frappe.erpnext_custom_stock_qty_listener = true;
}

function escape_tariff_html(value) {
    const element = document.createElement("span");
    element.textContent = String(value == null ? "" : value);
    return element.innerHTML;
}

function get_official_dga_url(url) {
    try {
        const parsed_url = new URL(url);
        if (
            parsed_url.protocol === "https:" &&
            parsed_url.hostname === "sirevuce.aduanas.gob.do"
        ) {
            return parsed_url.href;
        }
    } catch (error) {
        // Use the official landing page when the response has no valid URL.
    }

    return "https://sirevuce.aduanas.gob.do/Home/Report";
}

function render_dga_unavailable(message, url) {
    const official_url = escape_tariff_html(get_official_dga_url(url));
    return `
        <div class="alert alert-warning">
            ${escape_tariff_html(message)}
            <p class="mb-0 mt-2">
                <a href="${official_url}" target="_blank" rel="noopener noreferrer">
                    ${__("Abrir consulta oficial de la DGA")}
                </a>
            </p>
            <button type="button" class="btn btn-default btn-sm mt-2 erpnext-custom-manual-dga"
                data-official-url="${official_url}">
                ${__("Registrar tasas verificadas manualmente")}
            </button>
        </div>
    `;
}

function render_dga_tariff_details(details) {
    const rows = [
        [__("Partida arancelaria"), details.code],
        [__("Categoría"), details.category],
        [__("Descripción oficial"), details.description],
        [__("Gravamen arancelario"), details.duty_rate],
        [__("ITBIS de importación"), details.itbis_rate],
        [__("ISC específico"), details.isc_specific_rate],
        [__("ISC ad valorem"), details.isc_ad_valorem_rate],
    ];

    return `
        <table class="table table-bordered table-sm">
            <tbody>
                ${rows
                    .map(
                        ([label, value]) => `
                            <tr>
                                <th>${escape_tariff_html(label)}</th>
                                <td>${escape_tariff_html(value)}</td>
                            </tr>
                        `,
                    )
                    .join("")}
            </tbody>
        </table>
        <p class="text-muted small">
            ${__("Consulta informativa de importación en SIREVUCE; no sustituye una resolución vinculante de clasificación de la DGA.")}
        </p>
        <p class="small">
            <a href="${escape_tariff_html(get_official_dga_url(details.source_url))}" target="_blank" rel="noopener noreferrer">
                ${__("Ver detalle en SIREVUCE")}
            </a>
        </p>
    `;
}

function apply_dga_tariff_details(frm, details) {
    const fields = {
        custom_tariff_code: details.code,
        custom_tariff_category: details.category,
        custom_tariff_description: details.description,
        custom_tariff_duty_rate: details.duty_rate,
        custom_itbis_rate: details.itbis_rate,
        custom_isc_specific_rate: details.isc_specific_rate,
        custom_isc_ad_valorem_rate: details.isc_ad_valorem_rate,
        custom_tariff_last_checked: details.last_checked,
        custom_tariff_source_url: details.source_url,
    };

    Object.assign(frm.doc, fields);
    Object.keys(fields).forEach((fieldname) => frm.refresh_field(fieldname));
    frm.dirty();
}

function open_manual_dga_capture(frm, parent_dialog, source_url) {
    if (!frm.has_perm("write")) {
        frappe.msgprint(__("No tienes permiso para modificar este artículo."));
        return;
    }

    const capture_dialog = new frappe.ui.Dialog({
        title: __("Registrar datos verificados en la DGA"),
        fields: [
            { fieldtype: "Data", fieldname: "code", label: __("Partida arancelaria"), reqd: 1 },
            { fieldtype: "Small Text", fieldname: "category", label: __("Categoría") },
            { fieldtype: "Small Text", fieldname: "description", label: __("Descripción oficial"), reqd: 1 },
            { fieldtype: "Data", fieldname: "duty_rate", label: __("Gravamen arancelario"), reqd: 1 },
            { fieldtype: "Data", fieldname: "itbis_rate", label: __("ITBIS de importación"), reqd: 1 },
            { fieldtype: "Data", fieldname: "isc_specific_rate", label: __("ISC específico"), reqd: 1 },
            { fieldtype: "Data", fieldname: "isc_ad_valorem_rate", label: __("ISC ad valorem"), reqd: 1 },
            {
                fieldtype: "Data",
                fieldname: "source_url",
                label: __("Enlace oficial consultado"),
                options: "URL",
                default: get_official_dga_url(source_url),
                reqd: 1,
            },
            {
                fieldtype: "Check",
                fieldname: "confirmed",
                label: __("Confirmo que transcribí estos datos desde la consulta oficial de la DGA"),
            },
            {
                fieldtype: "HTML",
                fieldname: "warning",
                options: `<p class="text-muted small">${__("La captura manual no ha sido comprobada por el servidor. Verifica cada valor y el enlace antes de continuar.")}</p>`,
            },
        ],
        primary_action_label: __("Usar estos datos"),
        primary_action(values) {
            if (!values.confirmed) {
                frappe.msgprint(__("Confirma que verificaste los datos en el portal oficial."));
                return;
            }

            let parsed_url;
            try {
                parsed_url = new URL(String(values.source_url || "").trim());
            } catch (error) {
                frappe.msgprint(__("Introduce el enlace oficial de la consulta SIREVUCE."));
                return;
            }
            if (
                parsed_url.protocol !== "https:" ||
                parsed_url.hostname !== "sirevuce.aduanas.gob.do"
            ) {
                frappe.msgprint(__("El enlace debe pertenecer al portal oficial SIREVUCE."));
                return;
            }

            apply_dga_tariff_details(frm, {
                ...values,
                source_url: parsed_url.href,
                last_checked: frappe.datetime.now_datetime(),
            });
            capture_dialog.hide();
            parent_dialog.hide();
            frappe.show_alert({
                message: __(
                    "Se cargó la partida {0}. Guarda el artículo para conservar los datos.",
                    [values.code],
                ),
                indicator: "blue",
            });
        },
    });

    capture_dialog.show();
}

function show_dga_tariff_details(frm, search_dialog, match) {
    const detail_dialog = new frappe.ui.Dialog({
        title: __("Tasas oficiales de importación"),
        fields: [{ fieldtype: "HTML", fieldname: "details" }],
        primary_action_label: __("Usar esta partida"),
        primary_action() {
            if (!frm.has_perm("write")) {
                frappe.msgprint(__("No tienes permiso para modificar este artículo."));
                return;
            }

            apply_dga_tariff_details(frm, detail_dialog.tariff_details);
            detail_dialog.hide();
            search_dialog.hide();
            frappe.show_alert({
                message: __(
                    "Se cargaron los datos de la partida {0}. Guarda el artículo para conservarlos.",
                    [detail_dialog.tariff_details.code],
                ),
                indicator: "blue",
            });
        },
    });

    detail_dialog.show();
    detail_dialog.fields_dict.details.$wrapper.on(
        "click",
        ".erpnext-custom-manual-dga",
        function () {
            open_manual_dga_capture(frm, detail_dialog, this.dataset.officialUrl);
        },
    );
    detail_dialog.get_primary_btn().prop("disabled", true);
    detail_dialog.fields_dict.details.$wrapper.html(
        `<div class="text-muted">${__("Consultando SIREVUCE...")}</div>`,
    );

    frappe.call({
        method: "erpnext_custom.tariff.get_dga_tariff_details",
        args: { item_code: frm.doc.name, detail_id: match.detail_id },
    })
        .then((response) => {
            const details = response.message || {};
            if (details.unavailable) {
                detail_dialog.fields_dict.details.$wrapper.html(
                    render_dga_unavailable(details.message, details.official_url),
                );
                return;
            }

            detail_dialog.tariff_details = details;
            detail_dialog.fields_dict.details.$wrapper.html(
                render_dga_tariff_details(details),
            );
            detail_dialog.get_primary_btn().prop("disabled", false);
        })
        .catch(() => {
            detail_dialog.fields_dict.details.$wrapper.html(
                render_dga_unavailable(
                    __("No se pudieron leer las tasas. Verifica los datos en el portal oficial."),
                    `https://sirevuce.aduanas.gob.do/Home/Details/${encodeURIComponent(match.detail_id)}?Trades=1`,
                ),
            );
        });
}

function open_dga_tariff_search(frm) {
    const default_query =
        frm.doc.custom_material_composition || frm.doc.item_name || frm.doc.item_code || "";
    const search_dialog = new frappe.ui.Dialog({
        title: __("Buscar partida arancelaria en DGA"),
        fields: [
            {
                fieldtype: "Data",
                fieldname: "query",
                label: __("Producto, material, composición o código arancelario"),
                default: String(default_query).replace(/<[^>]*>/g, " ").trim().slice(0, 160),
                reqd: 1,
                description: __(
                    "Escribe al menos 3 caracteres; para buscar por código usa de 4 a 8 dígitos.",
                ),
            },
            { fieldtype: "HTML", fieldname: "results" },
        ],
        primary_action_label: __("Buscar en SIREVUCE"),
        primary_action(values) {
            const results_wrapper = search_dialog.fields_dict.results.$wrapper;
            results_wrapper.html(
                `<div class="text-muted">${__("Consultando el portal de la DGA...")}</div>`,
            );
            search_dialog.get_primary_btn().prop("disabled", true);

            frappe.call({
                method: "erpnext_custom.tariff.search_dga_tariff",
                args: { item_code: frm.doc.name, query: values.query },
            })
                .then((response) => {
                    const result = response.message || {};
                    if (result.unavailable) {
                        results_wrapper.html(
                            render_dga_unavailable(result.message, result.official_url),
                        );
                        search_dialog.get_primary_btn().prop("disabled", false);
                        return;
                    }

                    const matches = result.matches || [];
                    if (!matches.length) {
                        results_wrapper.html(`
                            <div class="alert alert-info">
                                ${__("SIREVUCE no encontró coincidencias. Prueba con otro nombre, material o código.")}
                                <p class="mb-0 mt-2">
                                    <a href="${escape_tariff_html(get_official_dga_url(result.official_url))}" target="_blank" rel="noopener noreferrer">
                                        ${__("Abrir consulta oficial de la DGA")}
                                    </a>
                                </p>
                            </div>
                        `);
                        search_dialog.get_primary_btn().prop("disabled", false);
                        return;
                    }

                    const result_buttons = matches
                        .map((match) => {
                            if (!/^\d+$/.test(String(match.detail_id || ""))) {
                                return "";
                            }

                            return `
                                <button type="button" class="btn btn-default btn-block text-left erpnext-custom-dga-match"
                                    data-detail-id="${escape_tariff_html(match.detail_id)}">
                                    <strong>${escape_tariff_html(match.code)}</strong>
                                    <span>${escape_tariff_html(match.description)}</span>
                                    <div class="text-muted small">${escape_tariff_html(match.category)}</div>
                                </button>
                            `;
                        })
                        .join("");
                    const limit_note = result.limited
                        ? `<p class="text-muted small">${__("Se muestran las primeras 30 coincidencias; afina la búsqueda si hace falta.")}</p>`
                        : "";

                    results_wrapper.html(`
                        <p>${__("Selecciona la descripción que corresponda a la composición y uso reales del producto:")}</p>
                        <div class="erpnext-custom-dga-results">${result_buttons}</div>
                        ${limit_note}
                        <p class="text-muted small mt-3">
                            ${__("La consulta es informativa; confirma la clasificación antes de usarla en una declaración aduanera.")}
                        </p>
                    `);
                })
                .catch(() => {
                    results_wrapper.html(
                        render_dga_unavailable(
                            __("No se pudo consultar SIREVUCE. Comprueba la conectividad del servidor o abre la consulta oficial."),
                            "https://sirevuce.aduanas.gob.do/Home/Report",
                        ),
                    );
                })
                .finally(() => search_dialog.get_primary_btn().prop("disabled", false));
        },
    });

    search_dialog.show();
    search_dialog.fields_dict.results.$wrapper.on(
        "click",
        ".erpnext-custom-dga-match",
        function () {
            show_dga_tariff_details(
                frm,
                search_dialog,
                { detail_id: this.dataset.detailId },
            );
        },
    );
    search_dialog.fields_dict.results.$wrapper.on(
        "click",
        ".erpnext-custom-manual-dga",
        function () {
            open_manual_dga_capture(frm, search_dialog, this.dataset.officialUrl);
        },
    );
}

frappe.ui.form.on("Item", {
    refresh(frm) {
        if (!frm.is_new()) {
            frm.add_custom_button(
                __("Consultar partida DGA"),
                () => open_dga_tariff_search(frm),
                __("Impuestos"),
            );
        }
    },
});