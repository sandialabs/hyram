#Copyright 2015-2026 National Technology & Engineering Solutions of Sandia, LLC (NTESS).
#Under the terms of Contract DE-NA0003525 with NTESS, the U.S. Government retains certain rights in this software.

#You should have received a copy of the GNU General Public License along with HyRAM+.
#If not, see https://www.gnu.org/licenses/.

import os
import datetime
import re


def params_as_str(param_dict):
    """

    Parameters
    ----------
    param_dict : dict
        dict of parameter names and values

    Returns : str
    -------
    string of params and values, one per line

    """
    sorted_params = sorted(param_dict)
    msg = "PARAMETERS:"
    for param in sorted_params:
        msg += "\n{:<48s}{}: {}".format('', param, param_dict[param])
    return msg


def clean_name(name):
    """
    Convert string name to alphanumeric lower-case
    """
    parsed = re.sub(r'\W+', '', name.lower())
    return parsed


def get_now_str():
    """
    Generates a string-formatted time, down to seconds
    """
    now = datetime.datetime.now()
    return now.strftime('%Y%m%d-%H%M%S')


def get_output_folder(dir_name=None):
    """
    Returns location of output folder
    and creates it if needed

    Parameters
    ----------
    dir_name : str, optional
        Name of temporary folder (default of None is cwd)

    Returns
    -------
    dir_path : str
        absolute path to output location
    """
    if dir_name is None:
        dir_path = os.getcwd()
    else:
        dir_path = os.path.join(os.getcwd(), dir_name)
        if not os.path.isdir(dir_path):
            os.makedirs(dir_path, exist_ok=True)

    return dir_path
