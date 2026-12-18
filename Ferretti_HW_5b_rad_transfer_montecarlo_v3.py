import argparse as ap
import time
import numpy as np
import matplotlib.pyplot as plt
import astropy.constants as const
import astropy.units as u

#Constants
sigma_t = const.sigma_T.to(u.cm**2).value #cm^2 --> this is the thomson cross section from part A
R_SUN = 6.9634e10 #cm --> from the assignment solar radius is 696,340km
H = 0.096 * R_SUN #for denominator of n(r)
R_END = 0.9 * R_SUN #no scattering byond--> 
                    #after R_END, electron density drops quickly and we can assume there are no more scatterings for photons
C = const.c.to(u.cm / u.s).value #speed of light using astropy units/constants converted to cm/s
N0 = 2.5e26 #cm^-3 --> coefficient in n_e(r)

#Sun model
def n_e(r): return N0 * np.exp(-r / H) #electron density as a function of radius
def mfp(r): return 1.0 / (n_e(r) * sigma_t) #mean free path function --> replacing l from part A


#calibration
def crossing_time(k, rng):
    """Slab k mean free paths thick, l = 1. Returns (transmitted?, time in l/c)."""
    x, mu, path = 0.0, 1.0, 0.0
    while True:
        s = -np.log(1.0 - rng.random())     # step length in units of l
        path += s                           # total distance traveled = time in l/c
        x += s * mu                         # progress along the slab axis
        if x < 0:
            return False, path              # reflected
        if x > k:
            return True, path               # transmitted
        mu = 2.0 * rng.random() - 1.0       # isotropic: mu = cos(theta) uniform


def calibrate(k=10, n_keep=1000, rng=None):
    """Collect n_keep transmitted crossing times. Returns (table, photons_run)."""
    times, n_run = [], 0
    while len(times) < n_keep:
        ok, T = crossing_time(k, rng)
        n_run += 1
        if ok:
            times.append(T)
    return np.array(times), n_run           # table is in units of l/c


#fast shell method --> cuts the sun into 2000 shells
def sun_photon_shells(m, s, k, rng, nshell=2000):
    edges = np.linspace(0, R_END, nshell + 1)
    rmid, dr = 0.5 * (edges[1:] + edges[:-1]), np.diff(edges)
    l = mfp(rmid)
    N = dr / (k * l)                                 # crossings per shell
    t = (l / C) * (N * m + np.sqrt(N) * s * rng.standard_normal(nshell))
    return t.sum()

#Outputs and argparsing starts here
#Command line Arg Parsing
def parse_args():
    p = ap.ArgumentParser(
        description="Monte Carlo photon escape time through the Sun "
                    "(calibration table from the Part 1 slab walk)."
    )
    p.add_argument("-k", type=float, default=10.0,
                   help="slab thickness in mean free paths for the calibration "
                        "(default: 10)")
    p.add_argument("--ncal", type=int, default=1000,
                   help="number of transmitted photons to keep in the "
                        "calibration table (default: 1000)")
    p.add_argument("--nshell", type=int, default=2000,
                   help="number of shells for the shell method (default: 2000)")
    p.add_argument("--seed", type=int, default=5,
                   help="random seed for reproducible runs")
    p.add_argument("--plot", action="store_true",
                   help="plot a histogram of the calibration crossing times, i.e. how long photons that are transmitted take to make it through a slab")
    p.add_argument("--save", type=str, default=None,
                   help="with --plot: save the figure to this file instead of showing it")
    args = p.parse_args()

    if args.k <= 0:
        p.error("-k must be positive")
    if args.ncal <= 0:
        p.error("--ncal must be positive")
    if args.nshell <= 0:
        p.error("--nshell must be positive")
    if args.save and not args.plot:
        p.error("--save only applies together with --plot")
    return args


def main():
    args = parse_args()
    rng = np.random.default_rng(args.seed)
    k = args.k

    print(f"Thomson cross-section: {sigma_t:.4e} cm^2")
    print(f"Mean free path:  center {mfp(0.0):.3e} cm,  at 0.9 R_sun {mfp(R_END):.3e} cm")
    #calibration
    print(f"\nCalibrating: {args.ncal} transmitted photons through a {k:g}-l slab...")
    t0 = time.perf_counter()
    T_table, n_run = calibrate(k, args.ncal, rng)
    print(f"[time] calibration: {time.perf_counter() - t0:.3f} s")
    m, s = T_table.mean(), T_table.std()
    print(f"Transmitted fraction: {args.ncal / n_run:.3f}  ({n_run} photons run)")
    print(f"Crossing time (units of l/c): mean = {m:.1f}, std = {s:.1f}")

    if args.plot:
        fig, ax = plt.subplots(figsize=(7, 5))
        ax.hist(T_table, bins=40)
        ax.set_xlabel("crossing time (units of l/c)")
        ax.set_ylabel("photons")
        ax.set_title(f"Transmitted photons through {k:g} mean free paths: Travel Time")
        if args.save:
            fig.savefig(args.save, dpi=150)
            print(f"Saved histogram to {args.save}")
        else:
            plt.show()

    #photon moving through sun
    t0 = time.perf_counter()
    t = sun_photon_shells(m, s, k, rng, args.nshell)
    print(f"[time] shell method: {time.perf_counter() - t0:.3f} s")
    print(f"Escape time (0 -> 0.9 R_sun): {t:.4f} s")
    # the mean is independent of density: l cancels
    print(f"Check: (m/k) * R_END / c = {(m / k) * R_END / C:.4f} s")

if __name__ == "__main__":
    main()