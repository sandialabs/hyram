#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

from math import prod
from typing import Union

from ..event_tree import check_probability_value

class DispenserFailureSet:
    """
    Fueling dispenser failure fault tree.

    All parameters are optional; default values will be used if not specified.

    Parameters
    ----------
    num_vehicles : int
        Number of vehicles at the facility.

    daily_fuelings : int
        Average number of fuelings per vehicle per day.

    vehicle_days : float
        Number of operating days in a year.

    failures : dict
        Failure types/modes for the dispenser.
        Keys are:

        - 'Nozzle, pop-off' : 
            Probability of dispenser failure by nozzle pop-off.
        - 'Nozzle, failure to close' : 
            Probability of dispenser failure by the nozzle failing to close.
        - 'Manual valve, failure to close' :
            Probability of dispenser failure by the manual valve failing to close.
        - 'Solenoid valves, failure to close' :
            Probability of dispenser failure by a solenoid valve failing to close.
        - 'Solenoid valves, common-cause failure' :
            Probability of dispenser failure by a cause making all solenoid valves
            fail to close (e.g., loss of connection to sensors).
        - 'Pressure-relief valve, failure to open' :
            Probability of dispenser failure by the pressure relief valve failing
            to open on demand.
        - 'Breakaway coupling, failure to close' :
            Probability of dispenser failure by the breakaway coupling
            failing to close.
        - 'Accident, overpressure during fueling' :
            Probability of dispenser failure by an overpressure accidentally
            occurring during fueling.
        - 'Accident, driveoff' :
            Probability of dispenser failure by a vehicle driving off while
            still attached to the dispenser.

    verbose : bool, optional
        Returns verbose logging information when `True`.
    """
    def __init__ (self,
                  num_vehicles:int=20,
                  daily_fuelings:Union[int, float]=2,
                  vehicle_days:Union[int, float]=250,
                  failures:dict[str, float]={
                    'Nozzle, pop-off': 8.191135225813216e-07,
                    'Nozzle, failure to close': 0.002,
                    'Manual valve, failure to close': 0.001,
                    'Solenoid valves, failure to close': 0.002,
                    'Solenoid valves, common-cause failure': 0.000127659574468085,
                    'Pressure-relief valve, failure to open': 8.001057112661898e-06,
                    'Breakaway coupling, failure to close': 9.937394415184339e-05,
                    'Accident, overpressure during fueling': 1.1279661481245145e-05,
                    'Accident, driveoff': 5.160415192262326e-05},
                  verbose:bool=False):
        self.num_vehicles = num_vehicles
        self.daily_fuelings = daily_fuelings
        self.vehicle_days = vehicle_days
        # TODO: refactor failures from a dictionary to individual arguments,
        # so that individual probabilities can be changed while others use defaults
        self.failures = failures
        self.check_failures()

        self.num_fuelings = self.calc_num_refuelings(self.num_vehicles,
                                                     self.daily_fuelings,
                                                     self.vehicle_days)

        self.prob_nozzle_release = self.calc_or_prob(self.failures['Nozzle, pop-off'],
                                                     self.failures['Nozzle, failure to close'])
        self.prob_mvalve_ftc = self.failures['Manual valve, failure to close']
        self.prob_svalves_ftc = self.calc_or_prob(self.failures['Solenoid valves, failure to close']**3,
                                                  self.failures['Solenoid valves, common-cause failure'])
        self.prob_driveoff = self.calc_and_prob(self.failures['Breakaway coupling, failure to close'],
                                                self.failures['Accident, driveoff'])
        self.prob_overp_rupture = self.calc_and_prob(self.failures['Accident, overpressure during fueling'],
                                                     self.failures['Pressure-relief valve, failure to open'])

        self.prob_accidents = self.calc_or_prob(self.prob_overp_rupture, self.prob_driveoff)
        self.prob_shutdown_fail = self.calc_and_prob(self.prob_svalves_ftc,
                                                     self.prob_mvalve_ftc,
                                                     self.prob_nozzle_release)
        self.prob_failure = self.calc_or_prob(self.prob_accidents, self.prob_shutdown_fail)

        self.freq_overp_rupture = self.num_fuelings * self.prob_overp_rupture
        self.freq_driveoff = self.num_fuelings * self.prob_driveoff
        self.freq_nozzle_release = self.num_fuelings * self.prob_nozzle_release
        self.freq_mvalve_ftc = self.num_fuelings * self.prob_mvalve_ftc
        self.freq_svalves_ftc = self.num_fuelings * self.prob_svalves_ftc

        self.freq_accidents = self.num_fuelings * self.prob_accidents
        self.freq_shutdown_fail = self.num_fuelings * self.prob_shutdown_fail
        self.freq_failure = self.num_fuelings * self.prob_failure

        if verbose:
            self.print_results()

    def print_results(self):
        print('DISPENSER FAILURE RESULTS')
        print('=========================')
        print(f'{self.num_fuelings} fuelings/yr ({self.num_vehicles} vehicles, ' +
              f'{self.daily_fuelings} fuel/day, {self.vehicle_days} days/yr)')
        print('-------------------------')
        for failure in self.failures:
            print(failure, self.failures[failure])
        print('-------------------------')
        print(f'Driveoff P {self.prob_driveoff:.3g}, F {self.freq_driveoff:.3g}/yr')
        print(f'Overpressure rupture P {self.prob_overp_rupture:.3g}, F {self.freq_overp_rupture:.3g}/yr')
        print(f'Nozzle release P {self.prob_nozzle_release:.3g}, F {self.freq_nozzle_release:.3g}/yr')
        print(f'Sol valve FTC P {self.prob_svalves_ftc:.3g}, F {self.freq_svalves_ftc:.3g}/yr')
        print(f'Shutdown fail P {self.prob_shutdown_fail:.3g}, F {self.freq_shutdown_fail:.3g}/yr')
        print(f'Accidents P {self.prob_accidents:.3g}, F {self.freq_accidents:.3g}/yr')
        print('-------------------------')
        print(f'Dispenser failure P {self.prob_failure:.3g}, F {self.freq_failure:.3g}/yr')

    def check_failures(self):
        failure_list = [
            'Nozzle, pop-off',
            'Nozzle, failure to close',
            'Manual valve, failure to close',
            'Solenoid valves, failure to close',
            'Solenoid valves, common-cause failure',
            'Pressure-relief valve, failure to open',
            'Breakaway coupling, failure to close',
            'Accident, overpressure during fueling',
            'Accident, driveoff'
        ]
        for failure in failure_list:
            prob = self.failures[failure]
            check_probability_value(prob)

    def calc_num_refuelings(self, num_vehicles, daily_fuelings, vehicle_days):
        num_fuelings = num_vehicles * daily_fuelings * vehicle_days
        return num_fuelings

    def calc_or_prob(self, *probs):
        # Calcualtes probability of OR gate for input probabilities
        # Assumes mutually-exclusive events
        return sum(probs)

    def calc_and_prob(self, *probs):
        # Calcualtes probability of AND gate for input probabilities
        # Assumes independant events
        return prod(probs)

    def to_dict(self):
        return {k:v for k, v in self.__dict__.items()
                if not (k.startswith('__') or k.startswith('failures'))
                and not callable(v)}

    def __str__(self):
        return f"Dispenser Failure Set: {self.freq_failure:.6g}/yr"

    def __repr__(self):
        str1 = 'Dispenser Failure Set - '
        str2 = ' - '.join(f'{name} | {value:.3g}'
                       for name, value in {'num_vehicles': self.num_vehicles,
                                           'daily_fuelings': self.daily_fuelings,
                                           'vehicle_days': self.vehicle_days}.items())
        str3 = ' - '.join(f'{name} | {value*100:.3g}%'
                       for name, value in self.failures.items())
        str4 = f' - Failure freq: {self.freq_failure:.3g}/yr'
        return str1 + str2 + ' - ' + str3 + str4
