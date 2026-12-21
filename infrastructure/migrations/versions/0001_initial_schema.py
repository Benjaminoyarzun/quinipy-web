"""Initial Quinipy Web schema.

Revision ID: 0001
Revises:
"""

from alembic import op
import sqlalchemy as sa


revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("username", sa.String(length=80), nullable=False, unique=True),
    )
    op.create_table(
        "jurisdictions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(length=80), nullable=False, unique=True),
    )
    op.create_table(
        "plays",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("numbers", sa.JSON(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_plays_owner_id", "plays", ["owner_id"])
    op.create_table(
        "favorites",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.UniqueConstraint("owner_id", "number", name="uq_favorite_owner_number"),
    )
    op.create_index("ix_favorites_owner_id", "favorites", ["owner_id"])
    op.create_table(
        "draws",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("jurisdiction_id", sa.Integer(), sa.ForeignKey("jurisdictions.id"), nullable=False),
        sa.Column("modality", sa.Text(), nullable=False),
        sa.Column("shift", sa.Text(), nullable=False),
        sa.Column("draw_date", sa.Date(), nullable=False),
        sa.Column("results_finalized", sa.Boolean(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_draws_draw_date", "draws", ["draw_date"])
    op.create_table(
        "draw_results",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("draw_id", sa.Integer(), sa.ForeignKey("draws.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("number", sa.Integer(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("draw_id", "position", name="uq_draw_result_position"),
    )
    op.create_index("ix_draw_results_draw_id", "draw_results", ["draw_id"])
    op.create_table(
        "draw_result_revisions",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("draw_id", sa.Integer(), sa.ForeignKey("draws.id", ondelete="CASCADE"), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("previous_number", sa.Integer(), nullable=False),
        sa.Column("replacement_number", sa.Integer(), nullable=False),
        sa.Column("changed_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_draw_result_revisions_draw_id", "draw_result_revisions", ["draw_id"])
    op.create_table(
        "participations",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("draw_id", sa.Integer(), sa.ForeignKey("draws.id"), nullable=False),
        sa.Column("play_id", sa.Integer(), sa.ForeignKey("plays.id", ondelete="SET NULL"), nullable=True),
        sa.Column("numbers_snapshot", sa.JSON(), nullable=False),
        sa.Column("stake_per_number", sa.Text(), nullable=True),
        sa.Column("investment_total", sa.Text(), nullable=True),
        sa.Column("multiplier_declared", sa.Text(), nullable=True),
        sa.Column("potential_prize_declared", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_participations_owner_id", "participations", ["owner_id"])
    op.create_index("ix_participations_draw_id", "participations", ["draw_id"])
    op.create_table(
        "declared_balances",
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), primary_key=True),
        sa.Column("amount", sa.Text(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "economic_movements",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("owner_id", sa.Integer(), sa.ForeignKey("users.id"), nullable=False),
        sa.Column("direction", sa.String(length=40), nullable=False),
        sa.Column("category", sa.Text(), nullable=False),
        sa.Column("amount", sa.Text(), nullable=False),
        sa.Column("participation_id", sa.Integer(), sa.ForeignKey("participations.id", ondelete="SET NULL"), nullable=True),
        sa.Column("occurred_on", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_index("ix_economic_movements_owner_id", "economic_movements", ["owner_id"])
    op.create_index("ix_economic_movements_occurred_on", "economic_movements", ["occurred_on"])
    op.create_index("ix_economic_movements_participation_id", "economic_movements", ["participation_id"])


def downgrade() -> None:
    op.drop_index("ix_economic_movements_occurred_on", table_name="economic_movements")
    op.drop_index("ix_economic_movements_participation_id", table_name="economic_movements")
    op.drop_index("ix_economic_movements_owner_id", table_name="economic_movements")
    op.drop_table("economic_movements")
    op.drop_table("declared_balances")
    op.drop_index("ix_participations_draw_id", table_name="participations")
    op.drop_index("ix_participations_owner_id", table_name="participations")
    op.drop_table("participations")
    op.drop_index("ix_draw_result_revisions_draw_id", table_name="draw_result_revisions")
    op.drop_table("draw_result_revisions")
    op.drop_index("ix_draw_results_draw_id", table_name="draw_results")
    op.drop_table("draw_results")
    op.drop_index("ix_draws_draw_date", table_name="draws")
    op.drop_table("draws")
    op.drop_index("ix_favorites_owner_id", table_name="favorites")
    op.drop_table("favorites")
    op.drop_index("ix_plays_owner_id", table_name="plays")
    op.drop_table("plays")
    op.drop_table("jurisdictions")
    op.drop_table("users")

