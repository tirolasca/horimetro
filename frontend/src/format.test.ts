import { describe, expect, it } from "vitest";
import { fmtDate, odometerDigits } from "./format";

describe("odometerDigits", () => {
  it("completa com zeros até 5 dígitos", () => expect(odometerDigits(1234).join("")).toBe("01234"));
  it("arredonda", () => expect(odometerDigits(99.6).join("")).toBe("00100"));
  it("não trunca valores acima de 99.999 h", () => expect(odometerDigits(123456).join("")).toBe("123456"));
  it("trata valores inválidos como zero", () => {
    expect(odometerDigits(NaN).join("")).toBe("00000");
    expect(odometerDigits(-5).join("")).toBe("00000");
  });
});

describe("fmtDate", () => {
  it("formata em pt-BR", () => expect(fmtDate("2026-12-15")).toBe("15/12/2026"));
  it("indica ausência de data", () => expect(fmtDate(null)).toBe("sem ritmo"));
});
