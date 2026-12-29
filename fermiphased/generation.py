"""Headless orchestration of the existing FermiPhased generation modes."""
import glob
import os

import numpy as np
import pandas as pd
from astropy.io import fits

from .remote import scp_transfer
from .templates import ScriptTemplates


class ScriptGenerator(ScriptTemplates):
    """Generate scripts from string-valued form fields and setup configuration.

    The caller supplies a status callback and may opt in to remote transfer.
    Like the original GUI, generation replaces existing .sh files in the
    selected local output directory, so use a dedicated output directory.
    """

    def __init__(self, fields, config, *, upload=False, status=print,
                 on_config_written=None, transfer=scp_transfer):
        self.fields = dict(fields)
        self.upload = upload
        self.status = status
        self.on_config_written = on_config_written or (lambda: None)
        self.transfer = transfer
        self.config = config


        self.SSH_HOST = self.config["ssh"]["host"]
        self.SSH_USERNAME = self.config["ssh"]["username"]
        self.SSH_KEY_PATH = self.config["ssh"]["key_path"]

        self.CLUSTER_FERMI_MAKE_DIR = self.config["paths"]["cluster_fermi_make_dir"]
        self.LOCAL_FERMI_MAKE_DIR = self.config["paths"]["local_fermi_make_dir"]

        self.LOCAL_GALDIFF_PATH = self.config["paths"]["galdiff_local"]
        self.CLUSTER_GALDIFF_PATH = self.config["paths"]["galdiff_cluster"]

        self.LOCAL_ISODIFF_PATH = self.config["paths"]["isodiff_local"]
        self.CLUSTER_ISODIFF_PATH = self.config["paths"]["isodiff_cluster"]

        self.CLUSTER_CAT_PATH = self.config["paths"]["catalog_cluster"]
        self.CLUSTER_EXT_CAT_PATH = self.config["paths"]["ext_catalog_cluster"]

        self.LOCAL_CAT_PATH = self.config["paths"]["catalog_local"]
        self.LOCAL_EXT_CAT_PATH = self.config["paths"]["ext_catalog_local"]

        self.CLUSTER_SCRIPT_PATH = self.config["env"]["conda_script"]
        self.FermiPyFermiTools_Installation = self.config["env"]["environment"]

        self.email = self.config["email"]
        self.FERMI_MAKE_DIR = self.LOCAL_FERMI_MAKE_DIR


    def generate_scripts(self):
        """Generate the scripts based on mode and save in the specified Remote Directory."""
        mode = self.fields["Mode"]
        # print(mode)
        working_dir = self.fields["Remote Directory"].strip()
        local_dir = self.fields["Local Directory"].strip()
        # REMOTE_PATH = working_dir
        # LOCAL_PATH=local_dir
        CORES = int(self.fields["Cores"])
        SRCNAME = self.fields["Source"]
        PARTITION = self.fields["Partition"]

        if not working_dir:
            self.status("Error: No remote directory selected!")
            return

        try:
            os.makedirs(local_dir, exist_ok=True)

            # Read user input values

            # period = float(self.fields["Period"])
            # t0 = float(self.fields["T0"])
            ra = float(self.fields["RA (J2000 Deg)"])
            dec = float(self.fields["DEC (J2000 Deg)"])
            rad = float(self.fields["Radius (Deg)"])

            emin = int(self.fields["Min Energy (MeV)"])
            emax = int(self.fields["Max Energy (MeV)"])
            ebins = int(self.fields["Number of Energy Bins"])
            event_file = self.fields["Event File"]
            sc_file = self.fields["Spacecraft File"]


            CORES = int(self.fields["Cores"])
            RUNTIME = self.fields["Runtime"]



            if mode == "Basic":
                period = float(self.fields["Period (Days)"])
                t0 = float(self.fields["T0 (MJD)"])
                phase_bins = int(self.fields["Number of Phase Bins"])
                tmin = float(self.fields["Min Time (MET)"])
                tmax = float(self.fields["Max Time (MET)"])

                for sh_file in glob.glob(os.path.join(local_dir, "*.sh")):
                    os.remove(sh_file)

                phases = list(range(1, phase_bins + 1))
                phase_chunks = [phases[i:i+CORES] for i in range(0, len(phases), CORES)]

                for chunk_id, phase_group in enumerate(phase_chunks):

                        script_blocks = []

                        i = chunk_id
                        block = "\n\n".join([
                            self.gen_header(i, working_dir, phase_bins,CORES,RUNTIME,self.FERMI_MAKE_DIR,PARTITION,self.CLUSTER_SCRIPT_PATH,self.FermiPyFermiTools_Installation),
                            self.gen_script(i, phase_bins, ra, dec, t0, period, event_file, sc_file),
                            self.gtselect_script(i, ra, dec, rad, tmin, tmax, emin, emax),
                            self.gtbin_script(i, sc_file, emin, emax, ebins, ra, dec),
                            self.gtltcube_script(i, sc_file, tmin, tmax),
                            self.gen_closer(phase_bins,working_dir, i,CORES,RUNTIME,PARTITION,self.FERMI_MAKE_DIR,self.email,self.CLUSTER_SCRIPT_PATH,self.FermiPyFermiTools_Installation)
                        ])

                        # run each phase in background
                        # block += " &\n"
                        script_blocks.append(block)

                        # still generate configs per phase
                        self.generate_config(
                            i, local_dir, event_file, sc_file,
                            ra, dec, rad, tmin, tmax, emin, emax, ebins,
                            self.CLUSTER_ISODIFF_PATH, self.CLUSTER_GALDIFF_PATH,
                            self.CLUSTER_CAT_PATH, self.CLUSTER_EXT_CAT_PATH
                        )

                        self.generate_analysis_script(i, local_dir, working_dir, phase_bins,SRCNAME,self.CLUSTER_EXT_CAT_PATH)

                        # wait for all background jobs in this chunk
                        script_blocks.append("wait\n")

                        script_content = "\n".join(script_blocks)

                        script_path = os.path.join(local_dir, f"phase_batch_{chunk_id}.sh")

                        with open(script_path, "w") as f:
                            f.write(script_content)



            if mode == "Adaptive (Fixed Counts) Binning - NOTE: Wait times may vary":
                try:
                    self.status("Starting adaptive (fixed-count) binning...")

                    num_counts = int(self.fields["Number of Counts"])
                    event_file = self.fields["Event File"].strip()
                    sc_file = self.fields["Spacecraft File"].strip()
                    emin = float(self.fields["Min Energy (MeV)"])
                    emax = float(self.fields["Max Energy (MeV)"])
                    ra = float(self.fields["RA (J2000 Deg)"])
                    dec = float(self.fields["DEC (J2000 Deg)"])
                    rad = float(self.fields["Radius (Deg)"])
                    tmin = float(self.fields["Min Time (MET)"])
                    tmax = float(self.fields["Max Time (MET)"])
                    ebins = int(self.fields["Number of Energy Bins"])
                    local_dir = self.fields["Local Directory"].strip()
                    working_dir = self.fields["Remote Directory"].strip()
                    filename = os.path.basename(event_file)
                    event_file_dir = os.path.join(working_dir,filename)

                    os.makedirs(local_dir, exist_ok=True)

                    # --- Load the FITS data ---
                    with fits.open(event_file) as hdul:
                        data = hdul[1].data
                        pulse_phase = data["PULSE_PHASE"][
                            (data["ENERGY"] > emin) & (data["ENERGY"] < emax)
                        ]

                    if len(pulse_phase) < num_counts:
                        self.status("Warning: Not enough counts for requested bin size.")
                        return

                    # --- Compute adaptive bins ---
                    sorted_phases = np.sort(pulse_phase)
                    num_bins = len(sorted_phases) // num_counts
                    bin_edges = np.array(
                        [sorted_phases[i * num_counts] for i in range(num_bins)] + [1.0]
                    )
                    bin_widths = np.diff(bin_edges)
                    bin_centers = 0.5 * (bin_edges[:-1] + bin_edges[1:])

                    # --- Save bin info ---
                    bin_info = pd.DataFrame({
                        "Bin Start": bin_edges[:-1],
                        "Bin End": bin_edges[1:],
                        "Bin Width": bin_widths,
                        "Bin Center": bin_centers
                    })
                    bin_info_path = os.path.join(local_dir, "adaptive_bins.csv")
                    bin_info.to_csv(bin_info_path, index=False)
                    self.status(f"📊 Saved adaptive bin info → {bin_info_path}")
                    for sh_file in glob.glob(os.path.join(local_dir, "*.sh")):
                        os.remove(sh_file)
                    # --- Generate scripts per adaptive bin ---
                    for i, (pmin, pmax) in enumerate(zip(bin_edges[:-1], bin_edges[1:]), start=1):
                        script_content = "\n\n".join([
                            self.gen_header(i, working_dir, phase_bins,CORES,RUNTIME,self.FERMI_MAKE_DIR,PARTITION,self.CLUSTER_SCRIPT_PATH,self.FermiPyFermiTools_Installation),
                            self.gtselect_script_adaptive(i, event_file_dir, ra, dec, rad, tmin, tmax, emin, emax, pmin, pmax),

#                             f"""gtselect infile={event_file} outfile=./ft1_00.fits \
# ra={ra} dec={dec} rad={rad} \
# tmin={tmin} tmax={tmax} emin={emin} emax={emax} \
# phasemin={pmin:.6f} phasemax={pmax:.6f} \
# zmin=0.0 zmax=90.0 evclass=128 evtype=3 convtype=-1 \
# evtable="EVENTS" chatter=3 clobber=yes debug=no gui=no mode="ql" """,
                            self.gtbin_script(i, sc_file, emin, emax, ebins, ra, dec),
                            self.gtltcube_script(i, sc_file, tmin, tmax),
                            self.gen_closer(phase_bins,working_dir, i,CORES,RUNTIME,PARTITION,self.FERMI_MAKE_DIR,self.email,self.CLUSTER_SCRIPT_PATH,self.FermiPyFermiTools_Installation),
                        ])

                        script_path = os.path.join(local_dir, f"phase_{i}.sh")
                        # self.generate_config(
                        #     i,
                        #     local_dir,
                        #     event_file,
                        #     sc_file,
                        #     ra,
                        #     dec,
                        #     rad,
                        #     tmin,
                        #     tmax,
                        #     emin,
                        #     emax,
                        #     ebins
                        # )
                        # self.generate_analysis_script(i, local_dir,working_dir,phase_bins)

                        # phase_dir = os.path.join(local_dir, f"{i}")
                        # os.makedirs(phase_dir, exist_ok=True)
                        # script_path = os.path.join(phase_dir, f"phase_{i}.sh")
                        with open(script_path, "w") as f:
                            f.write(script_content)

                    self.status(
                        f"Generated {num_bins} adaptive phase scripts in {local_dir}"
                    )

                    # Optional: Upload if toggle enabled
                    if self.upload:
                        self.status("Uploading adaptive scripts to cluster...")
                        self.transfer(local_dir, working_dir, self.config)

                except Exception as e:
                    self.status(f"Adaptive binning error: {e}")




            if mode == "Joint Epoch Fitting":
                phase_bins = int(self.fields["Number of Phase Bins"])

                tmins   = list(map(float, self.fields["Min Time (MET)"].split(',')))
                tmaxs   = list(map(float, self.fields["Max Time (MET)"].split(',')))
                t0s     = list(map(float, self.fields["T0 (MJD)"].split(',')))
                periods = list(map(float, self.fields["Period (Days)"].split(',')))

                if not (len(tmins) == len(tmaxs) == len(t0s) == len(periods)):
                    self.status("Error: T0s, Periods, Start times, and Stop times must have the same count.")
                    return

                # clean old scripts
                for sh_file in glob.glob(os.path.join(local_dir, "*.sh")):
                    os.remove(sh_file)

                phases = list(range(1, phase_bins + 1))
                phase_chunks = [phases[i:i+CORES] for i in range(0, len(phases), CORES)]

                for chunk_id, phase_group in enumerate(phase_chunks):

                        script_blocks = []


                        i = chunk_id
                        block = "\n\n".join([
                            self.gen_header(i, working_dir, phase_bins, CORES, RUNTIME,
                                            self.FERMI_MAKE_DIR, PARTITION,
                                            self.CLUSTER_SCRIPT_PATH,
                                            self.FermiPyFermiTools_Installation),

                            self.gen_script_multiple(i, phase_bins, ra, dec,
                                                     t0s, periods, event_file, sc_file,
                                                     tmins, tmaxs),

                            self.gtselect_script_multiple(i, ra, dec, rad,
                                                          tmins, tmaxs, emin, emax),

                            self.gtbin_script_multiple(i, sc_file, emin, emax, ebins, ra, dec),

                            self.gtltcube_script_multiple(i, sc_file, tmins, tmaxs),

                            self.gen_closer(phase_bins, working_dir, i, CORES, RUNTIME,
                                            PARTITION, self.FERMI_MAKE_DIR, self.email,
                                            self.CLUSTER_SCRIPT_PATH,
                                            self.FermiPyFermiTools_Installation)
                        ])

                        # run each phase in background
                        block += " &\n"
                        script_blocks.append(block)

                        # still generate configs per phase
                        self.generate_config(
                            i, local_dir, event_file, sc_file,
                            ra, dec, rad, tmins[0], tmaxs[0],  # (or pass full arrays if needed)
                            emin, emax, ebins,
                            self.CLUSTER_ISODIFF_PATH, self.CLUSTER_GALDIFF_PATH,
                            self.CLUSTER_CAT_PATH, self.CLUSTER_EXT_CAT_PATH
                        )

                        self.generate_analysis_script(i, local_dir, working_dir, phase_bins, SRCNAME,self.CLUSTER_EXT_CAT_PATH)

                        # wait for all jobs in chunk
                        script_blocks.append("wait\n")

                        script_content = "\n".join(script_blocks)

                        script_path = os.path.join(local_dir, f"phase_batch_{chunk_id}.sh")

                        with open(script_path, "w") as f:
                            f.write(script_content)

                self.status(f"Scripts successfully saved in: {local_dir}")

        except Exception as e:
            self.status(f"Error: {e}")
        if self.upload:
            self.status("Uploading scripts to the cluster...")
            self.transfer(local_dir, working_dir, self.config)
