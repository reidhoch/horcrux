pub(crate) fn add(left: u8, right: u8) -> u8 {
    left ^ right
}

pub(crate) fn mul(mut left: u8, mut right: u8) -> u8 {
    let mut product = 0;
    for _ in 0..8 {
        product ^= left & 0u8.wrapping_sub(right & 1);
        let high_bit_mask = 0u8.wrapping_sub(left >> 7);
        left = left.wrapping_shl(1) ^ (0x1b & high_bit_mask);
        right >>= 1;
    }
    product
}

pub(crate) fn div(numerator: u8, denominator: u8) -> Option<u8> {
    if denominator == 0 {
        return None;
    }

    let denominator_squared = mul(denominator, denominator);
    let denominator_fourth = mul(denominator_squared, denominator_squared);
    let denominator_eighth = mul(denominator_fourth, denominator_fourth);
    let denominator_sixteenth = mul(denominator_eighth, denominator_eighth);
    let denominator_thirty_second = mul(denominator_sixteenth, denominator_sixteenth);
    let denominator_sixty_fourth = mul(denominator_thirty_second, denominator_thirty_second);
    let denominator_128th = mul(denominator_sixty_fourth, denominator_sixty_fourth);

    let inverse = mul(
        mul(
            mul(
                mul(
                    mul(
                        mul(denominator_squared, denominator_fourth),
                        denominator_eighth,
                    ),
                    denominator_sixteenth,
                ),
                denominator_thirty_second,
            ),
            denominator_sixty_fourth,
        ),
        denominator_128th,
    );

    Some(mul(numerator, inverse))
}

#[cfg(test)]
mod tests {
    use super::{add, div, mul};

    #[test]
    fn addition_is_xor_for_all_byte_pairs() {
        for left in 0..=u8::MAX {
            for right in 0..=u8::MAX {
                assert_eq!(add(left, right), left ^ right);
            }
        }
    }

    #[test]
    fn multiplication_matches_aes_polynomial_vector() {
        assert_eq!(mul(0x57, 0x83), 0xc1);
    }

    #[test]
    fn division_reverses_multiplication_for_nonzero_divisors() {
        for divisor in 1..=u8::MAX {
            for dividend in 0..=u8::MAX {
                let quotient = div(dividend, divisor).expect("nonzero divisor");
                assert_eq!(mul(quotient, divisor), dividend);
            }
        }
    }

    #[test]
    fn division_rejects_zero_divisor() {
        assert_eq!(div(1, 0), None);
    }
}
