#!/usr/bin/env python3
"""
Show step-by-step calculation of reference candle number

This script demonstrates how the reference candle (n) is calculated
from the first candle's open price.
"""

import numpy as np
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def reduce_to_single_digit(number: int) -> int:
    """
    Reduce a number to a single digit by repeatedly summing its digits.

    Example: 75 -> 7+5=12 -> 1+2=3
    """
    steps = []
    original = number

    while number >= 10:
        digits = [int(d) for d in str(number)]
        digit_sum = sum(digits)
        steps.append(f"  {number} → {' + '.join(str(d) for d in digits)} = {digit_sum}")
        number = digit_sum

    if number == 0:
        number = 1
        steps.append("  0 → Set to 1 (special case)")

    return number, steps


def calculate_reference_candle(open_price: float, show_steps: bool = True):
    """
    Calculate reference candle number with step-by-step breakdown
    """
    if show_steps:
        print("="*80)
        print(f"Reference Candle Calculation for Open Price = {open_price}")
        print("="*80)
        print()

    # Step 1: Calculate square root
    sqrt_price = np.sqrt(open_price)
    if show_steps:
        print(f"Step 1: Calculate Square Root")
        print(f"  sqrt({open_price}) = {sqrt_price:.6f}")
        print()

    # Step 2: Multiply by 180
    multiplied = sqrt_price * 180
    if show_steps:
        print(f"Step 2: Multiply by 180")
        print(f"  {sqrt_price:.6f} × 180 = {multiplied:.6f}")
        print()

    # Step 3: Subtract 225
    subtracted = multiplied - 225
    if show_steps:
        print(f"Step 3: Subtract 225")
        print(f"  {multiplied:.6f} - 225 = {subtracted:.6f}")
        print()

    # Step 4: Modulo 360
    modulo = subtracted % 360
    if show_steps:
        print(f"Step 4: Modulo 360 (Get remainder after dividing by 360)")
        print(f"  {subtracted:.6f} ÷ 360 = {subtracted/360:.6f}")
        print(f"  Quotient: {int(subtracted/360)}")
        print(f"  Remainder: {modulo:.6f}")
        print(f"  So, {subtracted:.6f} mod 360 = {modulo:.6f}")
        print()

    # Step 5: Round
    rounded = round(modulo)
    if show_steps:
        print(f"Step 5: Round to Nearest Integer")
        print(f"  round({modulo:.6f}) = {rounded}")
        print()

    # Step 6: Reduce to single digit
    if show_steps:
        print(f"Step 6: Reduce to Single Digit (Sum digits repeatedly)")

    single_digit, reduction_steps = reduce_to_single_digit(rounded)

    if show_steps:
        for step in reduction_steps:
            print(step)
        print()

    # Final result
    if show_steps:
        print("="*80)
        print(f"FINAL RESULT: Reference Candle Number = {single_digit}")
        print("="*80)
        print()
        print(f"This means the {single_digit}th candle of the day will be used as")
        print(f"the reference candle (Cn) to determine high_n and low_n values.")
        print()

    return single_digit


def test_multiple_prices():
    """Test with multiple open prices"""
    print("\n" + "="*80)
    print("Testing Multiple Open Prices")
    print("="*80)
    print()

    test_prices = [25182, 24000, 23000, 26000, 22000, 20000]

    print(f"{'Open Price':<15} | {'Initial Value':<15} | {'Single Digit':<15}")
    print("-"*80)

    for price in test_prices:
        # Calculate without showing steps
        value = round(((np.sqrt(price) * 180) - 225) % 360)
        single_digit, _ = reduce_to_single_digit(int(value))
        print(f"{price:<15} | {value:<15} | {single_digit:<15}")

    print()


if __name__ == "__main__":
    # Show detailed calculation for 25182
    open_price = 25182

    if len(sys.argv) > 1:
        try:
            open_price = float(sys.argv[1])
        except ValueError:
            print(f"Invalid price: {sys.argv[1]}")
            print("Usage: python show_reference_calculation.py [open_price]")
            sys.exit(1)

    calculate_reference_candle(open_price)

    # Show comparison with other prices
    if open_price == 25182:
        test_multiple_prices()
