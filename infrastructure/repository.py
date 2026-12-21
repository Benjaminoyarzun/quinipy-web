from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from infrastructure.models import (
    DeclaredBalance,
    Draw,
    DrawResult,
    DrawResultRevision,
    EconomicMovement,
    Favorite,
    Jurisdiction,
    Participation,
    Play,
)


class SQLAlchemyQuinipyRepository:
    def __init__(self, session: Session):
        self.session = session

    def list_jurisdictions(self) -> list[str]:
        return list(self.session.scalars(select(Jurisdiction.name).order_by(Jurisdiction.id)))

    def list_plays(self, owner_id: int) -> list[dict]:
        rows = self.session.scalars(
            select(Play).where(Play.owner_id == owner_id).order_by(Play.updated_at.desc(), Play.id.desc())
        )
        return [self._play_dict(row) for row in rows]

    def get_play(self, owner_id: int, play_id: int) -> dict | None:
        row = self.session.scalar(select(Play).where(Play.id == play_id, Play.owner_id == owner_id))
        return self._play_dict(row) if row else None

    def save_play(self, owner_id: int, play_id: int | None, name: str, notes: str, numbers: list[int]) -> int:
        row = self.session.scalar(select(Play).where(Play.id == play_id, Play.owner_id == owner_id)) if play_id else None
        if play_id and row is None:
            raise ValueError("La jugada no existe o no pertenece a esta cuenta.")
        if row is None:
            row = Play(owner_id=owner_id, name=name, notes=notes, numbers=numbers)
            self.session.add(row)
        else:
            row.name = name
            row.notes = notes
            row.numbers = numbers
        self.session.commit()
        return row.id

    def delete_play(self, owner_id: int, play_id: int) -> None:
        row = self.session.scalar(select(Play).where(Play.id == play_id, Play.owner_id == owner_id))
        if row is None:
            raise ValueError("La jugada no existe o no pertenece a esta cuenta.")
        self.session.delete(row)
        self.session.commit()

    def get_favorites(self, owner_id: int) -> list[int]:
        return list(self.session.scalars(
            select(Favorite.number).where(Favorite.owner_id == owner_id).order_by(Favorite.number)
        ))

    def save_favorites(self, owner_id: int, numbers: list[int]) -> None:
        self.session.query(Favorite).filter(Favorite.owner_id == owner_id).delete()
        self.session.add_all(Favorite(owner_id=owner_id, number=number) for number in numbers)
        self.session.commit()

    def list_draws(self) -> list[dict]:
        rows = self.session.execute(
            select(Draw, Jurisdiction.name)
            .join(Jurisdiction, Draw.jurisdiction_id == Jurisdiction.id)
            .order_by(Draw.draw_date.desc(), Draw.id.desc())
        )
        return [self._draw_dict(draw, jurisdiction) for draw, jurisdiction in rows]

    def create_draw(self, jurisdiction: str, modality: str, shift: str, draw_date: date) -> int:
        jurisdiction_row = self.session.scalar(select(Jurisdiction).where(Jurisdiction.name == jurisdiction))
        if jurisdiction_row is None:
            raise ValueError("La jurisdicción no está en el catálogo.")
        row = Draw(
            jurisdiction_id=jurisdiction_row.id,
            modality=modality,
            shift=shift,
            draw_date=draw_date,
        )
        self.session.add(row)
        self.session.commit()
        return row.id

    def get_draw(self, draw_id: int) -> dict | None:
        row = self.session.execute(
            select(Draw, Jurisdiction.name)
            .join(Jurisdiction, Draw.jurisdiction_id == Jurisdiction.id)
            .where(Draw.id == draw_id)
        ).first()
        return self._draw_dict(*row) if row else None

    def get_results(self, draw_id: int) -> list[dict]:
        rows = self.session.scalars(
            select(DrawResult).where(DrawResult.draw_id == draw_id).order_by(DrawResult.position)
        )
        return [
            {"position": row.position, "number": row.number, "updated_at": row.updated_at}
            for row in rows
        ]

    def save_results(self, draw_id: int, results: dict[int, int]) -> None:
        draw = self.session.get(Draw, draw_id)
        if draw is None:
            raise ValueError("El sorteo seleccionado ya no existe.")
        added_position = False
        try:
            for position, number in results.items():
                row = self.session.scalar(
                    select(DrawResult).where(
                        DrawResult.draw_id == draw_id,
                        DrawResult.position == position,
                    )
                )
                if row is None:
                    self.session.add(DrawResult(draw_id=draw_id, position=position, number=number))
                    added_position = True
                elif row.number != number:
                    self.session.add(DrawResultRevision(
                        draw_id=draw_id,
                        position=position,
                        previous_number=row.number,
                        replacement_number=number,
                    ))
                    row.number = number
            if added_position:
                draw.results_finalized = False
            self.session.commit()
        except Exception:
            self.session.rollback()
            raise

    def list_result_revisions(self, draw_id: int) -> list[dict]:
        rows = self.session.scalars(
            select(DrawResultRevision)
            .where(DrawResultRevision.draw_id == draw_id)
            .order_by(DrawResultRevision.changed_at.desc(), DrawResultRevision.id.desc())
        )
        return [
            {
                "position": row.position,
                "previous_number": row.previous_number,
                "replacement_number": row.replacement_number,
                "changed_at": row.changed_at,
            }
            for row in rows
        ]

    def set_draw_finalized(self, draw_id: int, finalized: bool) -> None:
        row = self.session.get(Draw, draw_id)
        if row is None:
            raise ValueError("El sorteo seleccionado ya no existe.")
        row.results_finalized = finalized
        self.session.commit()

    def create_participation(
        self,
        owner_id: int,
        draw_id: int,
        play_id: int | None,
        numbers: list[int],
        stake_per_number: Decimal | None,
        investment_total: Decimal | None,
        multiplier_declared: Decimal | None,
        potential_prize_declared: Decimal | None,
        notes: str,
    ) -> int:
        if self.session.get(Draw, draw_id) is None:
            raise ValueError("El sorteo seleccionado ya no existe.")
        if play_id is not None and self.get_play(owner_id, play_id) is None:
            raise ValueError("La jugada no existe o no pertenece a esta cuenta.")
        row = Participation(
            owner_id=owner_id,
            draw_id=draw_id,
            play_id=play_id,
            numbers_snapshot=list(numbers),
            stake_per_number=format(stake_per_number, "f") if stake_per_number is not None else None,
            investment_total=format(investment_total, "f") if investment_total is not None else None,
            multiplier_declared=format(multiplier_declared, "f") if multiplier_declared is not None else None,
            potential_prize_declared=(
                format(potential_prize_declared, "f")
                if potential_prize_declared is not None
                else None
            ),
            notes=notes,
        )
        self.session.add(row)
        self.session.commit()
        return row.id

    def list_participations(self, owner_id: int) -> list[dict]:
        rows = self.session.execute(
            select(Participation, Draw, Jurisdiction.name)
            .join(Draw, Participation.draw_id == Draw.id)
            .join(Jurisdiction, Draw.jurisdiction_id == Jurisdiction.id)
            .where(Participation.owner_id == owner_id)
            .order_by(Participation.created_at.desc(), Participation.id.desc())
        )
        return [
            {
                "id": participation.id,
                "draw_id": draw.id,
                "play_id": participation.play_id,
                "draw": f"{jurisdiction} · {draw.modality} · {draw.shift} · {draw.draw_date}",
                "numbers": participation.numbers_snapshot,
                "stake_per_number": (
                    Decimal(participation.stake_per_number)
                    if participation.stake_per_number is not None
                    else None
                ),
                "investment_total": (
                    Decimal(participation.investment_total)
                    if participation.investment_total is not None
                    else None
                ),
                "multiplier_declared": (
                    Decimal(participation.multiplier_declared)
                    if participation.multiplier_declared is not None
                    else None
                ),
                "potential_prize_declared": (
                    Decimal(participation.potential_prize_declared)
                    if participation.potential_prize_declared is not None
                    else None
                ),
                "notes": participation.notes,
                "created_at": participation.created_at,
            }
            for participation, draw, jurisdiction in rows
        ]

    def get_declared_balance(self, owner_id: int) -> Decimal | None:
        row = self.session.get(DeclaredBalance, owner_id)
        return Decimal(row.amount) if row else None

    def set_declared_balance(self, owner_id: int, amount: Decimal) -> None:
        row = self.session.get(DeclaredBalance, owner_id)
        if row is None:
            row = DeclaredBalance(owner_id=owner_id, amount=format(amount, "f"))
            self.session.add(row)
        else:
            row.amount = format(amount, "f")
        self.session.commit()

    def add_economic_movement(
        self,
        owner_id: int,
        direction: str,
        category: str,
        amount: Decimal,
        occurred_on: date,
        notes: str,
        participation_id: int | None,
    ) -> int:
        if participation_id is not None:
            participation = self.session.scalar(
                select(Participation).where(
                    Participation.id == participation_id,
                    Participation.owner_id == owner_id,
                )
            )
            if participation is None:
                raise ValueError("La participación no existe o no pertenece a esta cuenta.")
        row = EconomicMovement(
            owner_id=owner_id,
            direction=direction,
            category=category,
            amount=format(amount, "f"),
            participation_id=participation_id,
            occurred_on=occurred_on,
            notes=notes,
        )
        self.session.add(row)
        self.session.commit()
        return row.id

    def list_economic_movements(self, owner_id: int) -> list[dict]:
        rows = self.session.scalars(
            select(EconomicMovement)
            .where(EconomicMovement.owner_id == owner_id)
            .order_by(EconomicMovement.occurred_on.desc(), EconomicMovement.id.desc())
        )
        return [
            {
                "id": row.id,
                "direction": row.direction,
                "category": row.category,
                "amount": Decimal(row.amount),
                "participation_id": row.participation_id,
                "occurred_on": row.occurred_on,
                "notes": row.notes,
            }
            for row in rows
        ]

    def draws_for_statistics(
        self,
        jurisdiction: str | None,
        modality: str | None,
        position: int,
        start_date: date | None,
        end_date: date | None,
    ) -> list[dict]:
        query = (
            select(DrawResult.number, Draw.draw_date, Draw.id)
            .join(Draw, DrawResult.draw_id == Draw.id)
            .join(Jurisdiction, Draw.jurisdiction_id == Jurisdiction.id)
            .where(
                DrawResult.position == position,
                Draw.results_finalized.is_(True),
            )
        )
        if jurisdiction:
            query = query.where(Jurisdiction.name == jurisdiction)
        if modality:
            query = query.where(Draw.modality == modality)
        if start_date:
            query = query.where(Draw.draw_date >= start_date)
        if end_date:
            query = query.where(Draw.draw_date <= end_date)
        rows = self.session.execute(query.order_by(Draw.draw_date, Draw.id))
        return [{"number": number, "draw_date": draw_date} for number, draw_date, _draw_id in rows]

    @staticmethod
    def _play_dict(row: Play) -> dict:
        return {
            "id": row.id,
            "name": row.name,
            "notes": row.notes,
            "numbers": list(row.numbers),
            "updated_at": row.updated_at,
        }

    @staticmethod
    def _draw_dict(row: Draw, jurisdiction: str) -> dict:
        return {
            "id": row.id,
            "jurisdiction": jurisdiction,
            "modality": row.modality,
            "shift": row.shift,
            "draw_date": row.draw_date,
            "results_finalized": row.results_finalized,
        }
