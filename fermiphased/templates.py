"""Build the existing shell, likelihood configuration, and analysis-driver files.

The embedded driver runs on the cluster; importing this module does not run
Fermitools or Fermipy. Scientific settings and generated text are preserved.
"""
import os
import numpy as np
import yaml


class ScriptTemplates:
    """Template methods shared by the headless generation service."""

    def gen_script(self, phase, phase_bins, ra, dec, t0, period, event_file, sc_file):
        """Make time cuts using gtmaketime to clean data."""
        cos_value = np.cos(360 / (2 * phase_bins) / 180 * np.pi)  # Precompute cosine
        return f"""gtmktime apply_filter=yes evfile={event_file} scfile={sc_file} outfile=${{PHASE}}.fits filter="COS(2*3.14159265359*(START/(86400)+ 51910-{t0} - ${{SHIFT}}*{period}*{1/phase_bins})/{period})>{cos_value} && COS(2*3.14159265359*(STOP/(86400)+ 51910-{t0} - ${{SHIFT}}*{period}*{1/phase_bins})/{period})>{cos_value} && (DATA_QUAL>0) && (LAT_CONFIG==1)" roicut=no"""


    def gen_script_multiple(self, phase, phase_bins, ra, dec, t0s, periods, event_file, sc_file,tmins,tmaxs):
        """Make time cuts using gtmaketime to clean data for multiple time ranges when using the joint analysis mode."""
        cos_value = np.cos(360 / (2 * phase_bins) / 180 * np.pi)  # Precompute cosine
        return f"""gtmktime apply_filter=yes evfile={event_file} scfile={sc_file} outfile=./{phase}.fits filter="(START > {tmins[0]}) && (START < {tmaxs[0]}) && (STOP > {tmins[0]}) && (STOP < {tmaxs[0]}) && COS(2*3.14159265359*( (START) /(86400)+ 51910-{t0s[0]} - {phase-1}*{periods[0]}*{1/phase_bins})/{periods[0]})>{cos_value} && COS(2*3.14159265359*(( STOP  )/(86400)+ 51910-{t0s[0]} - {phase-1}*{periods[0]}*{1/phase_bins})/{periods[0]})>{cos_value} || (START > {tmins[1]}) && (START < {tmaxs[1]}) && (STOP > {tmins[1]}) && (STOP < {tmaxs[1]}) && COS(2*3.14159265359*( (START) /(86400)+ 51910-{t0s[1]} - {phase-1}*{periods[1]}*{1/phase_bins})/{periods[1]})>{cos_value} && COS(2*3.14159265359*((STOP)/(86400)+ 51910-{t0s[1]} - {phase-1}*{periods[1]}*{1/phase_bins})/{periods[1]})>{cos_value} && (DATA_QUAL>0) && (LAT_CONFIG==1)" roicut=no"""


    def gtselect_script(self, phase, ra, dec, radius, tmin, tmax, emin, emax):
        """Make selection cuts using gtselect to assign phases to data for a standard analysis."""
        return f"""gtselect infile=./${{PHASE}}.fits outfile=./ft1_00.fits ra={ra} dec={dec} rad={radius} tmin={tmin} tmax={tmax} emin={emin} emax={emax} zmin=0.0 zmax=90.0 evclass=128 evtype=3 convtype=-1 evtable="EVENTS" chatter=3 clobber=yes debug=no gui=no mode="ql" """


    def gtselect_script_adaptive(self, phase, event_file_dir, ra, dec, radius, tmin, tmax, emin, emax,pmin,pmax):
        """Make selection cuts using gtselect to cut phase assigned events for an adaptive analysis (likely for a pulsar)."""
        # retun f"""gtselect infile="+str(event_file)+" outfile=./ft1_00.fits ra="+str(ra)+" dec="+str(dec)+" rad=15 tmin="+str(tmin)+" tmax="+str(tmax)+" phasemin="+str(phases[int(phase),0])+" phasemax="+str(phases[int(phase),1]) + " emin="+str(emin)+" emax="+str(emax)+" zmin=0.0 zmax=90.0 evclass=128 evtype=3 convtype=-1 evtable=\"EVENTS\" chatter=3 clobber=yes debug=no gui=no mode=\"ql\" """
        return f"""gtselect infile={event_file_dir} outfile=./ft1_00.fits ra={ra} dec={dec} rad={radius} tmin={tmin} tmax={tmax} emin={emin} emax={emax} phasemin={pmin} phasemax={pmax} zmin=0.0 zmax=90.0 evclass=128 evtype=3 convtype=-1 evtable="EVENTS" chatter=3 clobber=yes debug=no gui=no mode="ql" """


    def gtselect_script_multiple(self, phase, ra, dec, radius, tmins, tmaxs, emin, emax):
        """Make selection cuts using gtselect to assign phases to data for multiple time ranges when using the joint analysis mode."""
        return f"""gtselect infile=./{phase}.fits outfile=./ft1_00.fits ra={ra} dec={dec} rad={radius} tmin={tmins[0]} tmax={tmaxs[1]} emin={emin} emax={emax} zmin=0.0 zmax=90.0 evclass=128 evtype=3 convtype=-1 evtable="EVENTS" chatter=3 clobber=yes debug=no gui=no mode="ql" """


    def gtbin_script(self, phase, sc_file, emin, emax, ebins, ra, dec):
        """Bin using gtbin for the standard analysis mode."""
        return f"""gtbin evfile=./ft1_00.fits scfile={sc_file} outfile=./ccube_00.fits algorithm="ccube" ebinalg="LOG" emin={emin} emax={emax} enumbins={ebins} ebinfile=NONE tbinalg="LIN" tbinfile=NONE nxpix=200 nypix=200 binsz=0.1 coordsys="CEL" xref={ra} yref={dec} axisrot=0.0 rafield="RA" decfield="DEC" proj="AIT" hpx_ordering_scheme="RING" hpx_order=3 hpx_ebin=yes hpx_region= evtable="EVENTS" sctable="SC_DATA" efield="ENERGY" tfield="TIME" chatter=3 clobber=yes debug=no gui=no mode="ql" """


    def gtbin_script_multiple(self, phase, sc_file, emin, emax, ebins, ra, dec):
        """Bin using gtbin for multiple time ranges when using the joint analysis mode."""
        return f"""gtbin evfile=./ft1_00.fits scfile={sc_file} outfile=./ccube_00.fits algorithm="ccube" ebinalg="LOG" emin={emin} emax={emax} enumbins={ebins} ebinfile=NONE tbinalg="LIN" tbinfile=NONE nxpix=200 nypix=200 binsz=0.1 coordsys="CEL" xref={ra} yref={dec} axisrot=0.0 rafield="RA" decfield="DEC" proj="AIT" hpx_ordering_scheme="RING" hpx_order=3 hpx_ebin=yes hpx_region= evtable="EVENTS" sctable="SC_DATA" efield="ENERGY" tfield="TIME" chatter=3 clobber=yes debug=no gui=no mode="ql" """


    def gtltcube_script(self, phase, sc_file, tmin, tmax):
        """Bin using gtltcube for the standard analysis mode."""
        return f"""gtltcube evfile=./ft1_00.fits evtable="EVENTS" scfile={sc_file} sctable="SC_DATA" outfile=./ltcube_00.fits dcostheta=0.025 binsz=1.0 phibins=0 tmin={tmin} tmax={tmax} file_version="1" zmin=0.0 zmax=90.0 chatter=2 clobber=yes debug=no gui=no mode="ql" """


    def gtltcube_script_multiple(self, phase, sc_file, tmins, tmaxs):
        """Bin using gtltcube for multiple time ranges when using the joint analysis mode."""
        return f"""gtltcube evfile=./ft1_00.fits evtable="EVENTS" scfile={sc_file} sctable="SC_DATA" outfile=./ltcube_00.fits dcostheta=0.025 binsz=1.0 phibins=0 tmin={tmins[0]} tmax={tmaxs[1]} file_version="1" zmin=0.0 zmax=90.0 chatter=2 clobber=yes debug=no gui=no mode="ql" """


    def gen_header(self,phase, working_dir, phase_bins,cores,RUNTIME, FERMI_MAKE_DIR,PARTITION,CLUSTER_SCRIPT_PATH,FermiPyFermiTools_Installation):
        """Generate header of slurm script that will execute FermiTool scripts."""
        return f"""#!/bin/sh

#SBATCH -p {PARTITION}
#SBATCH --cpus-per-task={cores}
#SBATCH --gres=gpu:v100:4
#SBATCH -D {working_dir}
#SBATCH --export={FERMI_MAKE_DIR}
#SBATCH -t {RUNTIME}

. {CLUSTER_SCRIPT_PATH}


conda activate {FermiPyFermiTools_Installation}

run_phase (){{

PHASE=$1
SHIFT=$2

rm -rf ${{PHASE}}
mkdir -p ${{PHASE}}
cd ${{PHASE}}


"""


    def gen_closer(self, phase_bins, working_dir, phase, cores, RUNTIME, PARTITION,FERMI_MAKE_DIR,email,CLUSTER_SCRIPT_PATH,FermiPyFermiTools_Installation):
        """Generate closing script to execute python analysis script."""
        return f"""
cd ..
echo phase done
}}


CORES={cores}
PHASE_BINS={phase_bins}
PHASE={phase*cores}


BLOCK=phase//cores


END=$((PHASE + CORES -1))
N_BLOCKS=$(( (PHASE_BINS + CORES - 1) / CORES ))



for ((i=PHASE; i<=END && i<=PHASE_BINS-1; i++)); do
    run_phase $((i+1)) $((i)) &
done

wait


touch done_${{PHASE}}.flag
sleep 60


COUNT=$(find . -type f -name "done_*.flag" | wc -l)

if [ "$COUNT" -eq "$PHASE_BINS" ]; then
    echo "All $COUNT phases complete. Running analysis."
    for i in {{1..{phase_bins}}}
    do
    cp config.yaml $i
    done








    # =============================================================================
    # This is the script that creates directs FermiPhased to execute the reduction
    # of Fermi data. This process is set up to run on SLURM and requires SBATCH to
    # specify job details. Please update to match your job manager.
    # =============================================================================
    cat > analyze_script.sh << 'EOF'
#!/bin/sh
#SBATCH -p {PARTITION}
#SBATCH --cpus-per-task={cores}
#SBATCH --export={FERMI_MAKE_DIR}
#SBATCH -t {RUNTIME}
#SBATCH -D {working_dir}

#SBATCH --mail-type=END,FAIL
#SBATCH --mail-user={email}


. {CLUSTER_SCRIPT_PATH}

conda activate {FermiPyFermiTools_Installation}

python analyze_phases.py #Needs better parallelization - will be updated soon.
EOF


    sbatch analyze_script.sh
else
    echo "⏳ $COUNT/{phase_bins} phases done. Passing to another node..."
fi

"""


    def generate_config(self, phase, local_dir, event_file, sc_file, ra, dec,
                        radius, tmin, tmax, emin, emax, ebins,
                        CLUSTER_ISODIFF_PATH, CLUSTER_GALDIFF_PATH,
                        CLUSTER_CAT_PATH, CLUSTER_EXT_CAT_PATH ):
        """Generate a configuration script ``config.yaml'' for likelihood analysis."""
        config = {
            "data": {
                "evfile": "./ft1_00.fits",
                "scfile": sc_file,
                "ltcube": "./ltcube_00.fits",
            },
            "binning": {
                "roiwidth": radius,
                "binsz": radius/200,
                "binsperdec": 8,
                "enumbins": ebins,
            },
            "selection": {
                "emin": emin,
                "emax": emax,
                "zmax": 90,
                "evclass": 128,
                "evtype": 3,
                "ra": ra,
                "dec": dec,
                "tmin": tmin,
                "tmax": tmax,
            },
            "gtlike": {
                "edisp": True,
                "irfs": "P8R3_SOURCE_V3",
                "edisp_disable": ["isodiff"],
                "edisp_bins": -2,
            },
            "model": {
                "src_roiwidth": str(int(radius)+5),
                "galdiff": CLUSTER_GALDIFF_PATH,
                "isodiff": CLUSTER_ISODIFF_PATH,
                "catalogs": CLUSTER_CAT_PATH
            }
        }
        config_path = os.path.join(local_dir, "config.yaml")
        with open(config_path, "w") as f:
            yaml.dump(config, f, default_flow_style=False, sort_keys=False)

        self.status(f"Config saved: {config_path}")
        self.on_config_written()


    def generate_analysis_script(self, i, local_dir,working_dir,phase_bins,SRCNAME,CLUSTER_EXT_CAT_PATH):
        """Write a phase-analysis driver Python script."""
        script_content = f"""import os
import re
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
from math import *  # better to import only what you need
from fermipy.gtanalysis import GTAnalysis

os.environ["LATEXTDIR"] = "{CLUSTER_EXT_CAT_PATH}"

DEBUG = True
VERBOSITY = 4 if DEBUG else 0

def double_fig(*args):
    out = [np.array([args[0], args[0] + 1]).flatten()]
    for arg in args[1:]:
        out.append(np.array([arg, arg]).flatten())
    return out

def setup_gta(directory,phase_bin):
    phase_bin = phase_bin
    os.chdir(directory)
    match = re.search(r'{working_dir}(.*)', directory)
    string = match[1] if match else None

    gta = GTAnalysis(
        './config.yaml',
        optimizer={{'min_fit_quality': 3}},
        logging={{'verbosity': 3}}
    )
    gta.setup(optimizer={{
        'min_fit_quality': 3,
        'optimizer': "MINUIT",
        'retries': 1000,
        'max_iter': 1000
    }})
    gta.curvature('{SRCNAME}') #e eventually may save curvature test results  #

    gta.optimize() # At some point this will be replaced w a integrated model #

    gta.free_sources(distance=15, free=False)
    gta.free_source('{SRCNAME}', pars='norm')

    gta.fit(min_fit_quality=3, optimizer='MINUIT', retries=1000, tol=1e-8)
    gta.write_roi('norm', make_plots=True)

    gta.free_source('{SRCNAME}', free=True)

    gta.fit(min_fit_quality=3, optimizer='NEWMINUIT', retries=1000, tol=1e-8)
    gta.write_roi('spectral_pars', make_plots=True)

    # -------------------------
    # SED EXPORT
    # -------------------------
    sed = gta.sed('{SRCNAME}', use_local_index=True)
    TS_THRESH = 4
    MeV_erg = 1.60218e-6

    flux = sed["e2dnde"] * MeV_erg
    flux_err = sed["e2dnde_err"] * MeV_erg
    flux_err_lo = sed["e2dnde_err_lo"] * MeV_erg
    flux_err_hi = sed["e2dnde_err_hi"] * MeV_erg
    flux_ul = sed["e2dnde_ul95"] * MeV_erg
    ts = sed["ts"]

    flux_out = np.zeros_like(flux)
    flux_err_out = np.zeros_like(flux)
    is_ul = np.zeros_like(ts, dtype=bool)

    for i in range(len(ts)):
        if ts[i] < TS_THRESH:
            flux_out[i] = flux_ul[i]
            flux_err_out[i] = np.nan
            is_ul[i] = True
        else:
            flux_out[i] = flux[i]
            flux_err_out[i] = flux_err[i]

    df = pd.DataFrame({{
            "energy(MeV)":sed["e_ref"],
            "energy_min":sed["e_min"],
            "energy_max":sed["e_max"],
            "flux(MeV/cm2/s)":flux_out,
            "flux_err":flux_err_out,
            "ts":ts,
            "UL":is_ul
            }})

    df.to_csv(os.path.join(directory, f"{SRCNAME}_{{phase_bin}}_sed.csv"), index=False)



    return gta


def analyze_phases():
    gta_list = []
    base_dir = '{working_dir}'

    for d in sorted(os.listdir(base_dir), key=lambda x: int(x) if x.isdigit() else 1e9):
        phase_dir = os.path.join(base_dir, d)

        # only keep numeric directories (phase bins) just updated this....
        if not os.path.isdir(phase_dir) or not d.isdigit():
            continue

        phase_bin = int(d)
        print(f"--- Running phase bin {{phase_bin}} ---") # end update

        gta = setup_gta(phase_dir, phase_bin)
        gta_list.append(gta)

    return gta_list


def load_data_and_plot():
    fluxes, flux_err, ts = [], [], []
    num_bins = {phase_bins}
    spec_params = np.zeros((num_bins, 5))
    spec_errs = np.zeros((num_bins, 5))

    for i in range(num_bins):
        p = np.load(
            f'{working_dir}/{{i + 1}}/spectral_pars.npy',
            allow_pickle=True
        ).flat[0]

        src = p['sources']['{SRCNAME}']
        srctype = src['SpectrumType']

        fluxes.append(src['flux'])
        flux_err.append(src['flux_err'])
        ts.append(src['ts'])

        pars = src['spectral_pars']

        # -------------------------------
        # POWER LAW
        # -------------------------------
        if srctype == "PowerLaw":
            spec_params[i, 0] = pars['Prefactor']['value']
            spec_params[i, 1] = pars['Index']['value']

            spec_errs[i, 0] = pars['Prefactor']['error']
            spec_errs[i, 1] = pars['Index']['error']

        # -------------------------------
        # LOG PARABOLA
        # -------------------------------
        elif srctype == "LogParabola":
            spec_params[i, 0] = pars['norm']['value']
            spec_params[i, 1] = pars['alpha']['value']
            spec_params[i, 2] = pars['beta']['value']
            spec_params[i, 3] = pars['Eb']['value']

            spec_errs[i, 0] = pars['norm']['error']
            spec_errs[i, 1] = pars['alpha']['error']
            spec_errs[i, 2] = pars['beta']['error']
            spec_errs[i, 3] = pars['Eb']['error']

        # -------------------------------
        # PLEC4
        # -------------------------------
        elif srctype == "PLSuperExpCutoff4":
            spec_params[i, 0] = pars['Prefactor']['value']
            spec_params[i, 1] = pars['Index']['value']
            spec_params[i, 2] = pars['Expfactor']['value']
            spec_params[i, 3] = pars['ExpfactorS']['value']
            spec_params[i, 4] = pars['S']['value']

            spec_errs[i, 0] = pars['Prefactor']['error']
            spec_errs[i, 1] = pars['Index']['error']
            spec_errs[i, 2] = pars['Expfactor']['error']
            spec_errs[i, 3] = pars['ExpfactorS']['error']
            spec_errs[i, 4] = pars['S']['error']

        else:
            raise ValueError(f"Unknown SpectrumType")



    phase = np.arange(0, 1, 1 / num_bins)
    phase = np.append(phase, phase + 1)

    fluxes = np.append(fluxes, fluxes)
    flux_err = np.append(flux_err, flux_err)

    phase_half_width = np.full_like(phase, 1.0 / (2*num_bins))
    ts = np.append(ts, ts)

    spec_params = np.vstack([spec_params, spec_params])
    spec_errs = np.vstack([spec_errs, spec_errs])



    fig, axes = plt.subplots(4, 1, figsize=(20, 24), constrained_layout=True)
    ax1, ax2, ax3, axts = axes

    ax1.step(phase, fluxes * 1e8, "k", where='mid')
    ax1.errorbar(phase, fluxes * 1e8, yerr=flux_err * 1e8, fmt="k+")
    ax1.set_ylabel(r"Flux ($10^{{-8}}$ Ph cm$^{{-2}}$ s$^{{-1}}$)", fontsize=32)

    ax2.step(phase, spec_params[:, 1], "k", where='mid')
    ax2.errorbar(phase, spec_params[:, 1], yerr=spec_errs[:, 1], fmt="k+")
    ax2.set_ylabel(r'$\\alpha$', fontsize=32)


    ax3.step(phase, spec_params[:, 2], "k", where='mid')
    ax3.errorbar(phase, spec_params[:, 2], yerr=spec_errs[:, 2], fmt="k+")
    ax3.set_ylabel(r"$\\beta$", fontsize=32)


    axts.step(phase, ts, "k", where='mid')
    axts.set_ylabel("TS", fontsize=28)

    ax1.plot([],[],c="k",label="(A)")
    ax2.plot([],[],c="k",label="(B)")
    ax3.plot([],[],c="k",label="(C)")
    axts.plot([],[],c="k",label="(D)")

    ax1.legend(fontsize=20, frameon=False)
    ax2.legend(fontsize=20, frameon=False)
    ax3.legend(fontsize=20, frameon=False)
    axts.legend(fontsize=20, frameon=False)

    for ax in (ax1, ax2, ax3, axts):
        ax.set_xlim(0, 2)
        ax.axvline(1, color="gray", linestyle="--")
        ax.tick_params(axis='both', labelsize=24)

    ax1.set_xticks([])
    ax2.set_xticks([])
    ax3.set_xticks([])
    plt.xlabel("Phase", fontsize=28)
    plt.tight_layout()
    plt.savefig('{working_dir}/{SRCNAME}_phase_folded_lc.png')


    df = pd.DataFrame({{
        "phase": phase,
        "phase_hw": phase_half_width,
        "flux": fluxes,
        "flux_err": flux_err,
        "ts": ts
        }})

    for i in range(5):
        df[f"par_{i}"] = spec_params[:, i]
        df[f"par_{i}_err"] = spec_errs[:, i]
    df.to_csv('fluxes.csv', index=False)




    return spec_params, spec_errs, phase, fluxes, flux_err, ts

if __name__ == "__main__":

        analyze_phases()
        pars, errs, phase, fluxes, flux_err, ts = load_data_and_plot()

"""
        script_path = os.path.join(local_dir, "analyze_phases.py")
        with open(script_path, "w") as f:
            f.write(script_content)
        self.status(f"Analysis script written: {script_path}")
