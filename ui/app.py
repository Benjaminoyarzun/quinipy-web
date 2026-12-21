import csv
import hmac
import io
import os
from datetime import date
from decimal import Decimal
import streamlit as st

from application.services import QuinipyService, summarize_movement_categories
from domain.numbers import PARITY_GROUPS, analyze_history, filter_numbers
from infrastructure.database import create_session_factory
from infrastructure.repository import SQLAlchemyQuinipyRepository


st.set_page_config(page_title="Quinipy Web", page_icon="🎯", layout="wide")


@st.cache_resource
def get_session_factory():
    return create_session_factory()


def require_access() -> None:
    configured_password = os.environ.get("QUINIPY_ACCESS_PASSWORD")
    if not configured_password:
        st.error(
            "Falta configurar QUINIPY_ACCESS_PASSWORD. "
            "No publiques la aplicación sin proteger la cuenta."
        )
        st.stop()

    if st.session_state.get("authenticated"):
        return

    st.title("Quinipy Web")
    with st.form("access_form"):
        entered_password = st.text_input("Contraseña de acceso", type="password")
        submitted = st.form_submit_button("Ingresar")
    if submitted:
        if hmac.compare_digest(
            entered_password.encode("utf-8"),
            configured_password.encode("utf-8"),
        ):
            st.session_state["authenticated"] = True
            st.rerun()
        else:
            st.error("La contraseña no es válida.")
    st.stop()


def number_label(number: int) -> str:
    return f"{number:02}"


def amount_label(amount: Decimal | None) -> str:
    return format(amount, "f") if amount is not None else "No informado"


def draw_label(draw: dict) -> str:
    return (
        f"#{draw['id']} · {draw['jurisdiction']} · {draw['modality']} · "
        f"{draw['shift']} · {draw['draw_date']} · "
        f"{'confirmado' if draw['results_finalized'] else 'pendiente'}"
    )

def toggle_number(selection_key: str, number: int) -> None:
    selected = set(st.session_state[selection_key])

    if number in selected:
        selected.remove(number)
    else:
        selected.add(number)

    st.session_state[selection_key] = sorted(selected)


def show_number_selector(
    selection_key: str,
    default_numbers: list[int] | None = None,
    reset_token=None,
    favorite_numbers: list[int] | None = None,
    filtered_numbers: list[int] | None = None,
) -> list[int]:
    default_numbers = default_numbers or []
    favorite_set = set(favorite_numbers or [])
    filtered_set = set(filtered_numbers or [])
    token_key = f"{selection_key}_reset_token"

    if selection_key not in st.session_state:
        st.session_state[selection_key] = sorted(set(default_numbers))
        st.session_state[token_key] = reset_token

    elif st.session_state.get(token_key) != reset_token:
        st.session_state[selection_key] = sorted(set(default_numbers))
        st.session_state[token_key] = reset_token

    st.subheader("Selección de números")

    selected = set(st.session_state[selection_key])

    st.caption(
        f"{len(selected)} números seleccionados · "
        "Tocá un número para seleccionarlo o quitarlo."
    )
    st.caption(
        "★ Favorito · ● Seleccionado · × Coincide con el filtro heurístico. "
        "Las marcas no impiden seleccionar un número."
    )

    for start in range(0, 100, 5):
        columns = st.columns(5)

        for column, number in zip(columns, range(start, start + 5)):
            with column:
                is_selected = number in selected
                markers = []

                if is_selected:
                    markers.append("●")
                if number in favorite_set:
                    markers.append("★")
                if number in filtered_set:
                    markers.append("×")

                label = " ".join(markers + [number_label(number)])

                st.button(
                    label,
                    key=f"{selection_key}_button_{number}",
                    type="primary" if is_selected else "secondary",
                    use_container_width=True,
                    on_click=toggle_number,
                    args=(selection_key, number),
                )

    selected_numbers = sorted(st.session_state[selection_key])

    if selected_numbers:
        formatted = " · ".join(number_label(number) for number in selected_numbers)
        st.markdown(f"**Números elegidos:** {formatted}")
    else:
        st.info("Todavía no seleccionaste ningún número.")

    return selected_numbers

def show_plays(service: QuinipyService) -> None:
    st.header("Jugadas")

    feedback = st.session_state.pop("play_feedback", None)
    if feedback:
        if feedback["type"] == "success":
            st.success(feedback["message"])
        else:
            st.error(feedback["message"])

    plays = service.repository.list_plays(service.owner_id)

    options: list[int | None] = [None] + [play["id"] for play in plays]
    labels = {None: "Nueva jugada"}
    labels.update({
        play["id"]: f"#{play['id']} · {play['name'] or 'Sin nombre'}"
        for play in plays
    })

    selected_id = st.selectbox(
        "Jugada",
        options,
        format_func=lambda value: labels[value],
    )
    selected = next(
        (play for play in plays if play["id"] == selected_id),
        None,
    )

    selection_key = "play_numbers"
    default_numbers = selected["numbers"] if selected else []
    token_key = f"{selection_key}_reset_token"

    # Preparar la selección antes de mostrar las acciones.
    if selection_key not in st.session_state:
        st.session_state[selection_key] = sorted(set(default_numbers))
        st.session_state[token_key] = selected_id
    elif st.session_state.get(token_key) != selected_id:
        st.session_state[selection_key] = sorted(set(default_numbers))
        st.session_state[token_key] = selected_id

    if selected:
        st.info(
            f"Editando jugada **#{selected_id} · "
            f"{selected['name'] or 'Sin nombre'}**"
        )
    else:
        st.info("Creando una jugada nueva.")

    action_columns = st.columns(2)

    with action_columns[0]:
        st.subheader("Guardar")

        with st.form(f"play_form_{selected_id}"):
            name = st.text_input(
                "Nombre (opcional)",
                value=selected["name"] if selected else "",
                key=f"play_name_{selected_id}",
            )
            notes = st.text_area(
                "Notas (opcional)",
                value=selected["notes"] if selected else "",
                key=f"play_notes_{selected_id}",
            )
            save = st.form_submit_button(
                "Guardar jugada",
                use_container_width=True,
            )

        if save:
            try:
                current_numbers = sorted(st.session_state[selection_key])
                service.save_play(
                    current_numbers,
                    name,
                    notes,
                    selected_id,
                )
                st.session_state["play_feedback"] = {
                    "type": "success",
                    "message": (
                        "Jugada guardada correctamente."
                        if selected_id is None
                        else "Jugada actualizada correctamente."
                    ),
                }
                st.rerun()
            except ValueError as error:
                st.error(str(error))

    with action_columns[1]:
        st.subheader("Eliminar")

        confirmation_key = "confirm_delete_play_id"

        if not selected:
            st.caption("Seleccioná una jugada guardada para eliminarla.")
            st.session_state[confirmation_key] = None
        else:
            if st.session_state.get(confirmation_key) != selected_id:
                st.session_state[confirmation_key] = None

            if st.session_state[confirmation_key] is None:
                if st.button(
                    "Eliminar jugada",
                    use_container_width=True,
                ):
                    st.session_state[confirmation_key] = selected_id
            else:
                st.warning(
                    "¿Seguro que querés eliminar esta jugada? "
                    "Las participaciones anteriores conservarán sus números."
                )

                confirm_col, cancel_col = st.columns(2)

                with confirm_col:
                    if st.button(
                        "Sí, eliminar",
                        type="primary",
                        use_container_width=True,
                    ):
                        try:
                            service.delete_play(selected_id)
                            st.session_state[confirmation_key] = None
                            st.session_state["play_feedback"] = {
                                "type": "success",
                                "message": (
                                    "Jugada eliminada. Las participaciones "
                                    "conservan sus números."
                                ),
                            }
                            st.rerun()
                        except ValueError as error:
                            st.error(str(error))

                with cancel_col:
                    if st.button(
                        "Cancelar",
                        use_container_width=True,
                    ):
                        st.session_state[confirmation_key] = None

    st.divider()

    favorites = service.repository.get_favorites(service.owner_id)

    filter_enabled = st.checkbox(
        "Activar filtro heurístico respecto del último ganador",
        key="play_filter_enabled",
    )

    filtered_numbers = []
    if filter_enabled:
        previous_winner = st.number_input(
            "Último número ganador",
            min_value=0,
            max_value=99,
            value=0,
            step=1,
            key="play_previous_winner",
        )
        filtered_numbers = filter_numbers(int(previous_winner))

    selected_numbers = show_number_selector(
        selection_key=selection_key,
        default_numbers=default_numbers,
        reset_token=selected_id,
        favorite_numbers=favorites,
        filtered_numbers=filtered_numbers,
    )

    st.divider()
    st.subheader("Favoritos")

    with st.form("favorites_form"):
        new_favorites = st.multiselect(
            "Números favoritos",
            options=list(range(100)),
            default=favorites,
            format_func=number_label,
        )
        save_favorites = st.form_submit_button("Guardar favoritos")

    if save_favorites:
        try:
            service.save_favorites(new_favorites)
            st.session_state["play_feedback"] = {
                "type": "success",
                "message": "Favoritos guardados correctamente.",
            }
            st.rerun()
        except ValueError as error:
            st.error(str(error))


def parse_result_lines(text: str) -> dict[int, int]:
    result: dict[int, int] = {}
    for line_number, raw_line in enumerate(text.splitlines(), start=1):
        line = raw_line.strip()
        if not line:
            continue
        parts = line.replace(";", ",").replace("\t", ",").split(",")
        if len(parts) != 2:
            raise ValueError(f"Línea {line_number}: use posición,número.")
        try:
            position, number = (int(part.strip()) for part in parts)
        except ValueError:
            raise ValueError(f"Línea {line_number}: posición y número deben ser enteros.") from None
        if position in result:
            raise ValueError(f"Línea {line_number}: posición duplicada en la carga.")
        result[position] = number
    return result


def show_draws(service: QuinipyService) -> None:
    st.header("Sorteos y resultados")
    jurisdictions = service.repository.list_jurisdictions()
    with st.form("draw_form"):
        jurisdiction = st.selectbox("Jurisdicción", jurisdictions)
        modality = st.text_input("Modalidad")
        shift = st.text_input("Turno")
        draw_date = st.date_input("Fecha", value=date.today())
        create = st.form_submit_button("Crear sorteo")
    if create:
        try:
            service.create_draw(jurisdiction, modality, shift, draw_date)
            st.success("Sorteo creado; queda pendiente hasta cargar y confirmar resultados.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    draws = service.repository.list_draws()
    if not draws:
        st.info("Todavía no hay sorteos.")
        return

    draw_by_id = {draw["id"]: draw for draw in draws}
    draw_id = st.selectbox(
        "Sorteo a consultar",
        list(draw_by_id),
        format_func=lambda value: draw_label(draw_by_id[value]),
    )
    draw = draw_by_id[draw_id]

    st.subheader("Cargar o corregir posiciones")
    st.caption("Una línea por resultado, formato posición,número. Las posiciones se conservan.")
    with st.form("single_result_form"):
        single_position = st.number_input("Posición", min_value=1, value=1, step=1)
        single_number = st.number_input("Número (00-99)", min_value=0, max_value=99, value=0, step=1)
        save_single_result = st.form_submit_button("Guardar una posición")
    if save_single_result:
        try:
            service.save_results(draw_id, {int(single_position): int(single_number)})
            st.success("Resultado guardado.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    with st.form("results_form"):
        result_text = st.text_area("Carga en bloque", placeholder="1,07\n2,42\n3,00")
        save_results = st.form_submit_button("Guardar resultados")
    if save_results:
        try:
            service.save_results(draw_id, parse_result_lines(result_text))
            st.success("Resultados guardados.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    results = service.repository.get_results(draw_id)
    if results:
        st.dataframe(
            [
                {"Posición": row["position"], "Número": number_label(row["number"])}
                for row in results
            ],
            hide_index=True,
            use_container_width=True,
        )
    else:
        st.info("Este sorteo todavía no tiene resultados y permanece pendiente.")

    with st.form("finalized_form"):
        finalized = st.checkbox(
            "Confirmo que la carga actual representa todos los resultados disponibles",
            value=draw["results_finalized"],
        )
        set_finalized = st.form_submit_button("Actualizar confirmación")
    if set_finalized:
        try:
            service.set_draw_finalized(draw_id, finalized)
            st.success("Confirmación actualizada.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    revisions = service.repository.list_result_revisions(draw_id)
    if revisions:
        st.subheader("Historial de correcciones")
        st.dataframe(
            [
                {
                    "Posición": row["position"],
                    "Valor anterior": number_label(row["previous_number"]),
                    "Valor corregido": number_label(row["replacement_number"]),
                    "Fecha de corrección": row["changed_at"],
                }
                for row in revisions
            ],
            hide_index=True,
            use_container_width=True,
        )


def show_participations(service: QuinipyService) -> None:
    st.header("Participaciones")
    draws = service.repository.list_draws()
    plays = service.repository.list_plays(service.owner_id)
    if not draws:
        st.info("Crea un sorteo antes de registrar una participación.")
        return

    draw_by_id = {draw["id"]: draw for draw in draws}
    draw_id = st.selectbox(
        "Sorteo",
        list(draw_by_id),
        format_func=lambda value: draw_label(draw_by_id[value]),
        key="participation_draw",
    )
    play_by_id = {play["id"]: play for play in plays}
    play_options: list[int | None] = [None] + list(play_by_id)
    play_id = st.selectbox(
        "Jugada guardada (opcional)",
        play_options,
        format_func=lambda value: "Selección nueva" if value is None else (
            f"#{value} · {play_by_id[value]['name'] or 'Sin nombre'}"
        ),
    )
    defaults = play_by_id[play_id]["numbers"] if play_id is not None else []
    favorites = service.repository.get_favorites(service.owner_id)
    selected_numbers = show_number_selector(
        selection_key="participation_numbers",
        default_numbers=defaults,
        reset_token=play_id,
        favorite_numbers=favorites,
    )

    with st.form("participation_form"):
        stake = st.text_input("Importe por número (opcional; sin moneda configurada)")
        multiplier = st.text_input("Multiplicador informado (opcional; no se calcula)")
        potential_prize = st.text_input(
            "Premio potencial informado manualmente (opcional; no se calcula ni confirma)"
        )
        notes = st.text_area("Notas")
        save = st.form_submit_button("Registrar participación")

    if save:
        try:
            service.create_participation(
                draw_id,
                selected_numbers,
                play_id=play_id,
                stake_per_number=stake or None,
                multiplier_declared=multiplier or None,
                potential_prize_declared=potential_prize or None,
                notes=notes,
            )
            st.success("Participación registrada con una copia de los números actuales.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))


    participations = service.repository.list_participations(service.owner_id)
    if participations:
        st.subheader("Historial")
        st.dataframe(
            [
                {
                    "Sorteo": row["draw"],
                    "Números (snapshot)": ", ".join(number_label(n) for n in row["numbers"]),
                    "Importe por número": amount_label(row["stake_per_number"]),
                    "Inversión total declarada": amount_label(row["investment_total"]),
                    "Multiplicador informado": amount_label(row["multiplier_declared"]),
                    "Premio potencial informado": amount_label(row["potential_prize_declared"]),
                    "Notas": row["notes"],
                    "Registrada": row["created_at"],
                }
                for row in participations
            ],
            hide_index=True,
            use_container_width=True,
        )


def show_economy(service: QuinipyService) -> None:
    st.header("Registro económico")
    st.caption(
        "Registro opcional y declarado. No representa necesariamente dinero real. "
        "Los movimientos no alteran automáticamente el total declarado."
    )
    balance = service.repository.get_declared_balance(service.owner_id)
    st.metric("Total declarado", str(balance) if balance is not None else "Sin declarar")
    st.caption(
        "La moneda no está configurada; se conserva el importe decimal ingresado. "
        "Use coma o punto decimal, sin separadores de miles."
    )

    with st.form("balance_form"):
        amount = st.text_input(
            "Ajustar total declarado",
            value=format(balance, "f") if balance is not None else "",
        )
        update_balance = st.form_submit_button("Guardar total declarado")
    if update_balance:
        try:
            service.set_declared_balance(amount)
            st.success("Total declarado actualizado manualmente.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    st.subheader("Registrar movimiento")
    participations = service.repository.list_participations(service.owner_id)
    participation_by_id = {row["id"]: row for row in participations}
    participation_options: list[int | None] = [None] + list(participation_by_id)
    with st.form("movement_form"):
        direction = st.selectbox("Tipo de flujo", ("Ingreso", "Egreso", "Movimiento interno"))
        category = st.text_input("Concepto (por ejemplo, apuesta, premio cobrado, retiro o chanchito)")
        movement_amount = st.text_input("Importe")
        occurred_on = st.date_input("Fecha del movimiento", value=date.today())
        participation_id = st.selectbox(
            "Participación relacionada (opcional)",
            participation_options,
            format_func=lambda value: "Sin relación" if value is None else (
                f"Participación #{value} · {participation_by_id[value]['draw']}"
            ),
        )
        notes = st.text_area("Notas del movimiento")
        add_movement = st.form_submit_button("Guardar movimiento")
    if add_movement:
        try:
            service.add_economic_movement(
                direction,
                category,
                movement_amount,
                occurred_on,
                notes,
                participation_id=participation_id,
            )
            st.success("Movimiento registrado.")
            st.rerun()
        except ValueError as error:
            st.error(str(error))

    movements = service.repository.list_economic_movements(service.owner_id)
    if movements:
        st.subheader("Movimientos declarados")
        summary = summarize_movement_categories(movements)
        st.caption("Totales por flujo y concepto; no equivalen a un saldo neto calculado.")
        st.dataframe(
            [
                {
                    "Flujo": row["direction"],
                    "Concepto": row["category"],
                    "Total registrado": str(row["amount"]),
                }
                for row in summary
            ],
            hide_index=True,
            use_container_width=True,
        )
        st.dataframe(
            [
                {
                    "Fecha": row["occurred_on"],
                    "Flujo": row["direction"],
                    "Concepto": row["category"],
                    "Importe": str(row["amount"]),
                    "Participación": row["participation_id"] or "Sin relación",
                    "Notas": row["notes"],
                }
                for row in movements
            ],
            hide_index=True,
            use_container_width=True,
        )


def show_statistics(service: QuinipyService) -> None:
    st.header("Estadísticas históricas")
    draws = service.repository.list_draws()
    if not draws:
        st.info("Carga resultados de sorteos para consultar estadísticas.")
        return

    jurisdictions = service.repository.list_jurisdictions()
    jurisdiction = st.selectbox("Jurisdicción", ["Todas"] + jurisdictions)
    modalities = sorted({draw["modality"] for draw in draws})
    modality = st.selectbox("Modalidad", ["Todas"] + modalities)
    draw_dates = [draw["draw_date"] for draw in draws]
    date_columns = st.columns(2)
    start_date = date_columns[0].date_input("Desde", value=min(draw_dates))
    end_date = date_columns[1].date_input("Hasta", value=max(draw_dates))
    if start_date > end_date:
        st.error("La fecha inicial debe ser anterior o igual a la fecha final.")
        return
    position = st.number_input("Posición a analizar", min_value=1, value=1, step=1)
    rows = service.repository.draws_for_statistics(
        None if jurisdiction == "Todas" else jurisdiction,
        None if modality == "Todas" else modality,
        int(position),
        start_date,
        end_date,
    )
    if not rows:
        st.info("No hay datos para esos filtros y esa posición.")
        return

    absolute, relative, transitions = analyze_history(row["number"] for row in rows)
    st.caption(f"Resultados analizados: {len(rows)} · Posición: {position}")
    st.dataframe(
        [
            {
                "Grupo": group,
                "Frecuencia absoluta": absolute[group],
                "Frecuencia relativa": f"{relative[group]:.2%}",
            }
            for group in PARITY_GROUPS
        ],
        hide_index=True,
        use_container_width=True,
    )
    st.subheader("Transiciones consecutivas")
    st.dataframe(
        [
            {"Origen": source, **transitions[source]}
            for source in PARITY_GROUPS
        ],
        hide_index=True,
        use_container_width=True,
    )
    st.caption(
        "Estadística descriptiva de la posición seleccionada; no predice ni garantiza resultados."
    )


def csv_bytes(rows: list[dict]) -> bytes:
    if not rows:
        return b""
    output = io.StringIO(newline="")
    writer = csv.DictWriter(output, fieldnames=list(rows[0]))
    writer.writeheader()
    for row in rows:
        output_row = {}
        for key, value in row.items():
            if key in ("numbers", "numbers_snapshot") and isinstance(value, list):
                output_row[key] = ";".join(number_label(number) for number in value)
            else:
                output_row[key] = value
        writer.writerow(output_row)
    return output.getvalue().encode("utf-8-sig")


def show_exports(service: QuinipyService) -> None:
    st.header("Exportar datos")
    st.caption("Las exportaciones no reemplazan una copia de seguridad restaurable.")

    datasets = [
        ("jugadas.csv", service.repository.list_plays(service.owner_id)),
        ("sorteos.csv", service.repository.list_draws()),
        ("participaciones.csv", service.repository.list_participations(service.owner_id)),
        ("movimientos.csv", service.repository.list_economic_movements(service.owner_id)),
    ]
    for filename, rows in datasets:
        st.download_button(
            f"Descargar {filename}",
            data=csv_bytes(rows),
            file_name=filename,
            mime="text/csv",
            disabled=not rows,
        )

    st.subheader("Favoritos")
    favorites = service.repository.get_favorites(service.owner_id)
    st.download_button(
        "Descargar favoritos.csv",
        data=csv_bytes([{"number": number} for number in favorites]),
        file_name="favoritos.csv",
        mime="text/csv",
        disabled=not favorites,
    )

    st.subheader("Resultados posicionales")
    result_rows = []
    for draw in service.repository.list_draws():
        for result in service.repository.get_results(draw["id"]):
            result_rows.append({
                "draw_id": draw["id"],
                "jurisdiction": draw["jurisdiction"],
                "modality": draw["modality"],
                "shift": draw["shift"],
                "draw_date": draw["draw_date"],
                "position": result["position"],
                "number": number_label(result["number"]),
            })
    st.download_button(
        "Descargar resultados.csv",
        data=csv_bytes(result_rows),
        file_name="resultados.csv",
        mime="text/csv",
        disabled=not result_rows,
    )

    revision_rows = []
    for draw in service.repository.list_draws():
        for revision in service.repository.list_result_revisions(draw["id"]):
            revision_rows.append({
                "draw_id": draw["id"],
                "jurisdiction": draw["jurisdiction"],
                "modality": draw["modality"],
                "shift": draw["shift"],
                "draw_date": draw["draw_date"],
                "position": revision["position"],
                "previous_number": number_label(revision["previous_number"]),
                "replacement_number": number_label(revision["replacement_number"]),
                "changed_at": revision["changed_at"],
            })
    st.download_button(
        "Descargar correcciones.csv",
        data=csv_bytes(revision_rows),
        file_name="correcciones.csv",
        mime="text/csv",
        disabled=not revision_rows,
    )

    balance = service.repository.get_declared_balance(service.owner_id)
    balance_rows = [{"declared_balance": str(balance)}] if balance is not None else []
    st.download_button(
        "Descargar total declarado.csv",
        data=csv_bytes(balance_rows),
        file_name="total_declarado.csv",
        mime="text/csv",
        disabled=not balance_rows,
    )


def main() -> None:
    require_access()
    st.title("Quinipy Web")
    st.caption("Organización y análisis descriptivo de Quiniela; no constituye una predicción.")
    if st.sidebar.button("Cerrar sesión"):
        st.session_state["authenticated"] = False
        st.rerun()

    factory = get_session_factory()
    with factory() as session:
        service = QuinipyService(SQLAlchemyQuinipyRepository(session))
        page = st.sidebar.radio(
            "Secciones",
            ("Jugadas", "Sorteos y resultados", "Participaciones", "Economía", "Estadísticas", "Exportar"),
        )
        if page == "Jugadas":
            show_plays(service)
        elif page == "Sorteos y resultados":
            show_draws(service)
        elif page == "Participaciones":
            show_participations(service)
        elif page == "Economía":
            show_economy(service)
        elif page == "Estadísticas":
            show_statistics(service)
        else:
            show_exports(service)


if __name__ == "__main__":
    main()

