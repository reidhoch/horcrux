use crate::field::{add, div, mul};

pub(crate) fn evaluate(intercept: u8, coefficients: &[u8], x: u8) -> u8 {
    let mut result = 0;
    for coefficient in coefficients.iter().rev().chain(std::iter::once(&intercept)) {
        result = add(mul(result, x), *coefficient);
    }
    result
}

pub(crate) fn lagrange_basis(x_samples: &[u8]) -> Option<Vec<u8>> {
    let mut basis_values = Vec::with_capacity(x_samples.len());

    for (index, &sample) in x_samples.iter().enumerate() {
        let mut basis = 1;
        for (other_index, &other_sample) in x_samples.iter().enumerate() {
            if index != other_index {
                let numerator = other_sample;
                let denominator = add(sample, other_sample);
                basis = mul(basis, div(numerator, denominator)?);
            }
        }
        basis_values.push(basis);
    }

    Some(basis_values)
}

#[cfg(test)]
mod tests {
    use super::{evaluate, lagrange_basis};
    use crate::field::{add, mul};

    #[test]
    fn interpolation_recovers_the_polynomial_intercept() {
        let x_samples = [1, 3, 7];
        let expected = 0xa7;
        let coefficients = [0x3f, 0x92];
        let basis = lagrange_basis(&x_samples).expect("unique coordinates");
        let actual = x_samples
            .iter()
            .map(|&x| evaluate(expected, &coefficients, x))
            .zip(basis)
            .fold(0, |sum, (value, coefficient)| {
                add(sum, mul(value, coefficient))
            });

        assert_eq!(actual, expected);
    }

    #[test]
    fn interpolation_rejects_duplicate_coordinates() {
        assert!(lagrange_basis(&[1, 7, 1]).is_none());
    }
}
