# HyRAM+ Sphinx Documentation

## Configuration Files
There are two files that control the overall format and design of Sphinx: `conf.py` and `index.rst`.

### `index.rst`
This file establishes the organization of information on the site. It serves as the table of contents. Here, you list the files to show on the site, such as the TRM and Python package documentation. It also establishes the number of levels/depth per file in the table of contents. 

On this file is the “code” for the major sections on the website: the TRM and Python package contents. The block of code for each section starts with `.. toctree::`, which stands for table of contents tree. It tells Sphinx you are starting a new section. 

- `maxdepth` refers to the number of headings/subheadings within that section
- `caption` is where you type out how that section will be labeled on the website
- `hidden` means that you won’t be able to access links to those files from the homepage; rather, you will access them from the table of contents sidebar

Below the block of code for each section, you provide the file(s) being used.
These files must be `.rst` files.
When you list the files for the `toctree` directive, you do not include the `.rst` file extension because Sphinx assumes they are `.rst` files.

### `conf.py`
There are some things you may need to edit in this file, depending on your preferences:

- This file contains the extensions, such as the extensions to read docstrings
    - If you later want Sphinx to have a new ability, provide the extension in the extensions array
- To change authors, release number, and copyright information, go to the “Project information” section near the top of the file
- At the top, it contains the path to the `hyram` python package source code directory
    - If you choose to change the directory structure, be sure to edit this to reflect the changes
- If you choose to change the logo, the location of images, or the theme, you will find this in the “Options for HTML output” section of the file

## Technical Reference Manual
These files have a number of formatting rules, the basics of which you can find [here](https://www.sphinx-doc.org/en/master/usage/restructuredtext/basics.html).
Fortunately, if you want to just add text, all you have to do is insert it in the existing text blocks. 

If you want to add certain mathematical symbols, there is a code for each symbol.
You can look this up or see examples of them being used in these documents.
The equations follow a strict format, but you can see the formulas already present in these documents for examples of the formatting.

## Python Package Documentation
There is an `.rst` file for each subpackage, such as `phys` and `qra`, but also `qra.defaults` and `qra.uq`.
Within each of these `.rst` files, there is a block of code for each module.

You can manually add all the modules you want to include here as well as remove any you don’t want.
For example, you start by typing the title of the module as you want it to show on the website.
Below, after automodule, you put the module, with the path of the module, using periods.

You must follow this formatting convention:
- `members` tells Sphinx what member of the code you are using
- `undoc-members` means you are showing members that don’t have docstrings
- `show-inheritance` shows inheritance

## Running Sphinx Build
Any time you make edits to Sphinx, the docstrings, or add/delete/change modules of the `hyram` code, be sure to rerun the Sphinx build command.
First, delete the `build` folder; you are going to recreate that folder with updated files after running the build. 

To run the build, first install the requirements file using `pip`:

```pip install -r docs/requirements.txt ```

Then type the following command:

```sphinx-build -b html docs build```

The public documentation website is built automatically by GitHub, as specified in the `.github/workflows/sphinx.yml` file.
