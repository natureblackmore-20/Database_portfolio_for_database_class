"""Code-first Pydantic and SQLAlchemy contract for repaired maintenance data."""

import sys
from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import (
    CheckConstraint,
    Column,
    Date,
    ForeignKey,
    Integer,
    MetaData,
    Numeric,
    String,
    Table,
    UniqueConstraint,
    create_engine,
    event,
)
from sqlalchemy.engine import Engine
from sqlalchemy.schema import CreateTable


class Machine(BaseModel):
    machine_id: int = Field(gt=0)
    serial_no: str = Field(min_length=3)
    site: str = Field(min_length=1)
    installed: date

    @field_validator("serial_no")
    @classmethod
    def serial_has_prefix(cls, value: str) -> str:
        if not value.startswith("SN-"):
            raise ValueError("serial numbers must start with 'SN-'")
        return value


class Technician(BaseModel):
    technician_id: int = Field(gt=0)
    name: str = Field(min_length=1)


class Part(BaseModel):
    part_no: str = Field(min_length=1)
    description: str = Field(min_length=1)
    unit_price: Decimal = Field(gt=0, max_digits=9, decimal_places=2)


class MaintenanceJob(BaseModel):
    job_id: int = Field(gt=0)
    machine_id: int = Field(gt=0)
    technician_id: int = Field(gt=0)
    done_on: date
    part_nos: list[str] = Field(default_factory=list)


class JobPart(BaseModel):
    job_id: int = Field(gt=0)
    part_no: str = Field(min_length=1)


metadata = MetaData()

machine_t = Table(
    "machine",
    metadata,
    Column("machine_id", Integer, primary_key=True),
    Column("serial_no", String, nullable=False),
    Column("site", String, nullable=False),
    Column("installed", Date, nullable=False),
    UniqueConstraint("serial_no", name="uq_machine_serial"),
    CheckConstraint(
        "length(serial_no) > 3 AND serial_no GLOB 'SN-*'",
        name="ck_machine_serial_prefix",
    ),
)

technician_t = Table(
    "technician",
    metadata,
    Column("technician_id", Integer, primary_key=True),
    Column("name", String, nullable=False),
)

part_t = Table(
    "part",
    metadata,
    Column("part_no", String, primary_key=True),
    Column("description", String, nullable=False),
    Column("unit_price", Numeric(9, 2), nullable=False),
    CheckConstraint("unit_price > 0", name="ck_part_positive_price"),
)

maint_job_t = Table(
    "maint_job",
    metadata,
    Column("job_id", Integer, primary_key=True),
    Column("machine_id", Integer, ForeignKey("machine.machine_id"), nullable=False),
    Column(
        "technician_id",
        Integer,
        ForeignKey("technician.technician_id"),
        nullable=False,
    ),
    Column("done_on", Date, nullable=False),
)

job_part_t = Table(
    "job_part",
    metadata,
    Column("job_id", Integer, ForeignKey("maint_job.job_id"), primary_key=True),
    Column("part_no", String, ForeignKey("part.part_no"), primary_key=True),
)


def build_engine() -> Engine:
    engine = create_engine("sqlite://")

    @event.listens_for(engine, "connect")
    def enable_sqlite_foreign_keys(dbapi_connection, _connection_record) -> None:
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    return engine


def main() -> None:
    engine = build_engine()
    metadata.create_all(engine)

    with engine.connect() as connection:
        foreign_keys_enabled = connection.exec_driver_sql(
            "PRAGMA foreign_keys"
        ).scalar_one()
        print(f"SQLite foreign_keys enabled: {foreign_keys_enabled}", file=sys.stderr)

    for table in (machine_t, technician_t, part_t, maint_job_t, job_part_t):
        print(f"{CreateTable(table).compile(engine)};\n")

    example_machine = Machine(
        machine_id=1,
        serial_no="SN-88120",
        site="Gütersloh",
        installed="2019-03-11",
    )
    print(
        f"Validated example machine: {example_machine.model_dump()}",
        file=sys.stderr,
    )


if __name__ == "__main__":
    main()
