from typing import Literal

from pydantic import BaseModel, ConfigDict, model_validator


class SerialOracle(BaseModel):
    model_config = ConfigDict(extra="ignore")

    port: str
    baudrate: int
    request: str | None = None
    expect: str


class LcdOracle(BaseModel):
    model_config = ConfigDict(extra="ignore")

    mode: Literal["screen_text", "framebuffer", "manual_observation"]
    expect_text: str | None = None
    capture_source: str | None = None

    @model_validator(mode="after")
    def validate_expect_text(self) -> "LcdOracle":
        if self.mode == "screen_text" and self.expect_text in (None, ""):
            raise ValueError("screen_text mode requires expect_text")
        return self


class VerificationContract(BaseModel):
    model_config = ConfigDict(extra="ignore")

    verification_mode: str | None = None
    serial_oracle: SerialOracle | None = None
    serial_request: str | None = None
    serial_expect: str | None = None
    tcp_expect: str | None = None
    lcd_oracle: LcdOracle | None = None

    @model_validator(mode="after")
    def validate_serial_contract_shape(self) -> "VerificationContract":
        if self.serial_oracle is not None and (
            self.serial_request not in (None, "") or self.serial_expect not in (None, "")
        ):
            raise ValueError("serial_oracle cannot be combined with top-level serial_request or serial_expect")
        return self
