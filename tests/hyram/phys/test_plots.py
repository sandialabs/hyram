#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import os
import unittest

import numpy as np
import matplotlib.pyplot as plt

from hyram.phys import Orifice, Fluid, Jet, Flame
from hyram.phys._plots import plot_contour
from hyram.utilities import misc_utils


VERBOSE = False
OUTPUT_DIR = 'out'


class TestContourPlots(unittest.TestCase):
    t_amb = 300  # K
    orifice_diameter = 0.0254  # m
    dischage_coefficent = 1
    ambient_pressure = 101325  # Pa
    p_rel = 60e5  # Pa

    orifice = Orifice(orifice_diameter, dischage_coefficent)
    amb_fluid = Fluid(species='air', P=ambient_pressure, T=t_amb)
    rel_fluid = Fluid(species='hydrogen', T=t_amb, P=p_rel)

    jet_object_horizontal = Jet(rel_fluid, orifice, amb_fluid,
                                    verbose=VERBOSE)

    jet_object_vertical = Jet(rel_fluid, orifice, amb_fluid,
                                    theta0=np.pi/2,
                                    verbose=VERBOSE)

    flame_object = Flame(rel_fluid, orifice, amb_fluid)

    @classmethod
    def setUpClass(cls):
        # These tests call savefig directly rather than going through an API
        # that prepares the folder, so create it here; otherwise the run
        # depends on some earlier test module having made it as a side effect.
        misc_utils.get_output_folder(OUTPUT_DIR)

    def test_auto_limits_horizontal(self):
        fig = plot_contour(data_type="mole", jet_or_flame=self.jet_object_horizontal, vlims=None)
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'test_auto_limits_h.png')
        fig.savefig(filename)
        plt.close(fig)

    def test_auto_limits_vertical(self):
        fig = plot_contour(data_type="mole", jet_or_flame=self.jet_object_vertical, vlims=None)
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'test_auto_limits_v.png')
        fig.savefig(filename)
        plt.close(fig)

    def test_set_limits_horizontal(self):
        fig = plot_contour(data_type="mole", jet_or_flame=self.jet_object_horizontal, xlims=(0, 20), ylims=(-2, 2), contour_levels=0.1)
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'test_set_limits_h.png')
        fig.savefig(filename)
        plt.close(fig)

    def test_set_limits_vertical(self):
        fig = plot_contour(data_type="mole", jet_or_flame=self.jet_object_vertical, xlims=(-2, 2), ylims=(0, 20), contour_levels=0.1)
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'test_set_limits_v.png')
        fig.savefig(filename)
        plt.close(fig)

    def test_temp_plot(self):
        fig = plot_contour(data_type="temperature", jet_or_flame=self.flame_object, xlims=(0, 20), ylims=(-2.5, 5))
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'test_temp.png')
        fig.savefig(filename)
        plt.close(fig)

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            plot_contour(data_type="test", jet_or_flame=self.jet_object_horizontal)

    def test_temp_plot_from_flame(self):
        fig = self.flame_object.plot_temps()
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'test_temp_from_flame.png')
        fig.savefig(filename)
        plt.close(fig)

    def test_heatflux_plot_from_flame(self):
        fig = self.flame_object.plot_heat_flux_sliced(savefig=False)
        self.assertTrue(fig is not None)

        filename = os.path.join(OUTPUT_DIR, 'heatflux_from_flame.png')
        fig.savefig(filename)
        plt.close(fig)

