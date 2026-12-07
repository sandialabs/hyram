#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

"""Reuse flow solutions within one worker's UQ QRA evaluations.

Flow, flame, and jet solutions depend on release and ambient states, orifice and
nozzle parameters, and release angle. They do not depend on leak frequencies,
occupants, ignition probabilities, or dispenser failures. Studies that vary only the
latter inputs can therefore reuse most of each sample's computation. Studies that
sample a release state simply miss the cache with negligible overhead.

The UQ runner installs the cache separately in each worker process. Its lifetime is
limited to one analysis, preventing reuse across unrelated runs. Tests verify that
cached and uncached metrics are identical.

The cache is bounded because a study that continually varies release states would
otherwise retain solved flows for every sample. On overflow, all entries are dropped
together: flames and jets are keyed through their developing flows, so independent
entry eviction would break the related set.
"""
import logging

from hyram.qra import analysis as qra_analysis
from hyram.qra import effects as qra_effects
from hyram.phys import DevelopingFlow, Flame, Jet
from hyram.phys._therm import Combustion

from .. import app_settings

log = logging.getLogger(app_settings.APPNAME)

# Distinct release states to hold before dropping everything. Each one costs a flame and
# a jet per leak size; five leak sizes puts the ceiling at a few hundred solved flows.
MAX_STATES = 64

_flows = {}
_flames = {}
_jets = {}
_chems = {}
_installed = False


def _fluid_key(fluid):
    """Return a stable cache key for a fluid state.

    Parameters
    ----------
    fluid : Fluid
        Fluid state consumed by the flow solvers.

    Returns
    -------
    tuple
        Species, temperature, pressure, and density at the accepted precision.

    Notes
    -----
    Rounding ignores insignificant sampling noise. Species is stringified because a
    blend is represented by a dictionary.
    """
    return (str(fluid.species), round(float(fluid.T), 9),
            round(float(fluid.P), 6), round(float(fluid.rho), 9))


def _hashable(value):
    """Return whether a value can participate in a cache key.

    Parameters
    ----------
    value : object
        Candidate key value.

    Returns
    -------
    bool
        Whether ``value`` is hashable.
    """
    try:
        hash(value)
    except TypeError:
        return False
    return True


def _drop_if_full():
    """Clear all related cache entries after the state limit is exceeded."""
    if len(_flows) > MAX_STATES:
        log.debug("UQ flow cache exceeded %d states; dropping it", MAX_STATES)
        clear()


class _CachedDevelopingFlow:
    """Construct or reuse a ``DevelopingFlow`` for one release state.

    This is intentionally not a subclass. ``__new__`` returns the backend class so
    downstream type checks retain their original behavior.
    """

    def __new__(cls, fluid, orifice, ambient, mdot=None,
                theta0=0, x0=0, y0=0,
                lam=1.16, betaA=0.28,
                nn_specification=None,
                T_establish_min=-1,
                suppressWarnings=False, verbose=False):
        """Return the flow matching the backend constructor arguments.

        Parameters
        ----------
        fluid : Fluid
            Released fluid state.
        orifice : Orifice
            Release orifice.
        ambient : Fluid
            Ambient fluid state.
        mdot : float or None
            Optional prescribed mass flow rate.
        theta0, x0, y0 : float
            Initial release angle and coordinates.
        lam, betaA : float
            Developing-flow model parameters.
        nn_specification : dict or None
            Notional-nozzle model configuration.
        T_establish_min : float
            Minimum temperature used while establishing the flow.
        suppressWarnings, verbose : bool
            Backend diagnostic controls; these do not change cache identity.

        Returns
        -------
        DevelopingFlow
            Cached or newly solved backend flow.
        """
        # The None default expands to the same spec DevelopingFlow defaults to, kept
        # as a sentinel so the shared dict cannot be mutated between callers. The QRA
        # path always passes the nozzle model, so the default is mirrored here only
        # to keep this signature drop-in for the class it stands in for.
        if nn_specification is None:
            nn_specification = {'conserve_momentum': True, 'T': 'solve_energy'}
        key = (_fluid_key(fluid), _fluid_key(ambient),
               round(float(orifice.d), 12), round(float(orifice.Cd), 9),
               None if mdot is None else round(float(mdot), 12),
               theta0, x0, y0, lam, betaA, repr(sorted(nn_specification.items()))
               if isinstance(nn_specification, dict) else repr(nn_specification),
               T_establish_min)

        if key not in _flows:
            _drop_if_full()
            flow = DevelopingFlow(
                fluid, orifice, ambient, mdot=mdot, theta0=theta0, x0=x0, y0=y0,
                lam=lam, betaA=betaA, nn_specification=nn_specification,
                T_establish_min=T_establish_min, suppressWarnings=suppressWarnings,
                verbose=verbose)
            # Flame and jet are looked up by the state their flow came from rather than
            # by the flow object: an id() would go stale the moment the cache is dropped
            # and a new flow lands on the same address.
            flow._uq_cache_key = key
            _flows[key] = flow
        return _flows[key]


class _CachedCombustion:
    """Construct or reuse combustion properties for one ambient state."""

    def __new__(cls, fluid, numpoints=100, verbose=False):
        """Return cached combustion properties.

        Parameters
        ----------
        fluid : Fluid
            Ambient fluid state.
        numpoints : int
            Number of points in the combustion lookup.
        verbose : bool
            Backend diagnostic control.

        Returns
        -------
        Combustion
            Cached or newly constructed backend combustion properties.
        """
        key = (_fluid_key(fluid), numpoints)
        if key not in _chems:
            chem = Combustion(fluid, numpoints=numpoints, verbose=verbose)
            # Flames are looked up partly by the chem they were built with. The key
            # is stamped on the instance, like the flow's: an id() would go stale
            # the moment the cache is dropped and a new chem landed on the same
            # address, and the fluid state cannot be recovered from the chem alone
            # (it does not retain numpoints).
            chem._uq_cache_key = key
            _chems[key] = chem
        return _chems[key]


def _derived_key(developing_flow, kwargs):
    """Return a derived-solution key when every input has value identity.

    Parameters
    ----------
    developing_flow : DevelopingFlow
        Flow from which the flame or jet is derived.
    kwargs : dict
        Additional backend constructor arguments.

    Returns
    -------
    tuple or None
        Cache key, or ``None`` when an input cannot be keyed safely.
    """
    flow_key = getattr(developing_flow, '_uq_cache_key', None)
    if flow_key is None:
        return None
    # verbose only decides what is printed while solving, not what is solved.
    extras = tuple(sorted((name, value) for name, value in kwargs.items()
                          if name != 'verbose'))
    if not all(_hashable(value) for _, value in extras):
        return None
    return (flow_key, extras)


class _CachedFlame:
    """Construct or reuse flames derived from cached flows."""

    @staticmethod
    def from_developed_flow(developing_flow, chem=None, **kwargs):
        """Return a flame derived from the supplied flow.

        Parameters
        ----------
        developing_flow : DevelopingFlow
            Backend flow used to construct the flame.
        chem : Combustion or None
            Optional combustion properties.
        **kwargs
            Additional arguments for ``Flame.from_developed_flow``.

        Returns
        -------
        Flame
            Cached or newly solved backend flame.
        """
        key = _derived_key(developing_flow, kwargs)
        chem_key = None if chem is None else getattr(chem, '_uq_cache_key', None)
        if key is None or (chem is not None and chem_key is None):
            # An uncached flow, or a chem built outside this seam, has no value
            # identity; solve without caching rather than guess at one.
            return Flame.from_developed_flow(developing_flow=developing_flow,
                                             chem=chem, **kwargs)
        key = key + (chem_key,)
        if key not in _flames:
            _flames[key] = Flame.from_developed_flow(
                developing_flow=developing_flow, chem=chem, **kwargs)
        return _flames[key]


class _CachedJet:
    """Construct or reuse jets derived from cached flows."""

    @staticmethod
    def from_developed_flow(developing_flow, **kwargs):
        """Return a jet derived from the supplied flow.

        Parameters
        ----------
        developing_flow : DevelopingFlow
            Backend flow used to construct the jet.
        **kwargs
            Additional arguments for ``Jet.from_developed_flow``.

        Returns
        -------
        Jet
            Cached or newly solved backend jet.
        """
        key = _derived_key(developing_flow, kwargs)
        if key is None:
            return Jet.from_developed_flow(developing_flow=developing_flow, **kwargs)
        if key not in _jets:
            _jets[key] = Jet.from_developed_flow(
                developing_flow=developing_flow, **kwargs)
        return _jets[key]


def install():
    """Route QRA flow-solution construction through the cache.

    Installation is idempotent and safe in a worker initializer.
    """
    global _installed
    if _installed:
        return
    qra_analysis.DevelopingFlow = _CachedDevelopingFlow
    qra_analysis.Combustion = _CachedCombustion
    qra_effects.Flame = _CachedFlame
    qra_effects.Jet = _CachedJet
    _installed = True


def uninstall():
    """Restore backend constructors and clear all cached solutions."""
    global _installed
    qra_analysis.DevelopingFlow = DevelopingFlow
    qra_analysis.Combustion = Combustion
    qra_effects.Flame = Flame
    qra_effects.Jet = Jet
    _installed = False
    clear()


def clear():
    """Clear all solved flows, flames, jets, and combustion properties."""
    _flows.clear()
    _flames.clear()
    _jets.clear()
    _chems.clear()


def stats() -> dict:
    """Return cache entry counts for diagnostics and tests.

    Returns
    -------
    dict
        Entry counts for flows, flames, jets, and combustion properties.
    """
    return {'flows': len(_flows), 'flames': len(_flames),
            'jets': len(_jets), 'chems': len(_chems)}
