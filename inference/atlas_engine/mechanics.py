"""Textbook relations between isotropic elastic constants. Inputs and outputs in GPa."""


def youngs_modulus(bulk, shear):
    return 9 * bulk * shear / (3 * bulk + shear)


def poisson_ratio(bulk, shear):
    return (3 * bulk - 2 * shear) / (2 * (3 * bulk + shear))


def vickers_hardness(bulk, shear):
    """Tian, Xu and Zhao (2012), "Microscopic theory of hardness and design of novel superhard crystals". An empirical fit."""
    return 0.92 * (shear / bulk) ** 1.137 * shear ** 0.708


def derived(bulk, shear):
    return {'youngs_modulus': youngs_modulus(bulk, shear), 'poisson_ratio': poisson_ratio(bulk, shear),
            'vickers_hardness': vickers_hardness(bulk, shear), 'pugh_ratio': bulk / shear}
