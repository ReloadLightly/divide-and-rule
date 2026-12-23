"""M4 study text is in manuscript/credit.tex."""
from .paper import macros, save, table


def generate(rows):
    save("credit", table(rows, [
        ("All vs masked through 1,000", "mixed/active-blind/AA", 100, 3),
        ("All vs omit first sale", "mixed/active-once/AA"),
        ("All vs masked after first RR", "mixed/refusal-blindR/AA"),
        ("First AA vs RR, all credited", "mixed/active-refusal/AA"),
        ("First AA vs RR, masked", "mixed/blind-blindR/AA"),
        ("Difference in credit effects", "mixed/feedbackXsale/AA"), ("", None),
        ("Early vs baseline", "mixed/early-base/AA"),
        ("Late vs baseline", "mixed/late-base/AA"),
        ("Early vs late, first AA", "mixed/early-late/AA"),
        ("Early vs late, first RR", "mixed/earlyR-lateR/AA"),
        ("Early vs late, flat exploration", "mixed/flatE-flatL/AA"), ("", None),
        ("All vs masked, 650/650", "5/active-blind/AA"),
        ("All vs masked, 650/800", "6/active-blind/AA"),
        ("All vs masked, 800/650", "9/active-blind/AA")]))
    save("creditnumbers", macros(rows, [
        ("CreditSign", "mixed/active/AA"),
        ("MaskedSign", "mixed/blind/AA"),
        ("CreditEffect", "mixed/active-blind/AA", "mean", 100, 3),
        ("CreditLow", "mixed/active-blind/AA", "lo", 100, 3),
        ("CreditHigh", "mixed/active-blind/AA", "hi", 100, 3),
        ("CreditVisits", "mixed/active-blind/visit1k", "mean", 1, 1),
        ("FinalVisits", "mixed/active-blind/visits", "mean", 1, 1),
        ("CreditProfit", "mixed/active-blind/trainingProfit", "mean", 1),
        ("CreditPanel", "mixed/active-blind/panel"),
        ("CreditRobust", "mixed/active-blind/robust"),
        ("CreditRepeat", "mixed/active/repeat"),
        ("MaskedRepeat", "mixed/blind/repeat"),
        ("CreditEscape", "mixed/active/returnRR"),
        ("MaskedEscape", "mixed/blind/returnRR"),
        ("CreditRefuse", "mixed/refusal/AA"),
        ("AfterRefusalPanel", "mixed/earlyR-lateR/panel"),
        ("AfterSalePanel", "mixed/early-late/panel")]))
