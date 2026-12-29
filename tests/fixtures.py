"""Test fixtures with fake cluster directories; never transfer."""
import os
from pathlib import Path
import numpy as np
import yaml
from astropy.io import fits

CONFIG={
    'ssh': {'host':'cluster.invalid','username':'fixture','key_path':'/unused/key'},
    'paths': {'cluster_fermi_make_dir':'/remote/4FGL_Make','local_fermi_make_dir':'/local/4FGL_Make',
              'galdiff_local':'/local/gal.fits','isodiff_local':'/local/iso.txt',
              'galdiff_cluster':'/remote/gal.fits','isodiff_cluster':'/remote/iso.txt',
              'catalog_cluster':'/remote/catalog.fit','ext_catalog_cluster':'/remote/Extended',
              'catalog_local':'/local/catalog.fit','ext_catalog_local':'/local/Extended'},
    'env':{'conda_script':'/remote/conda.sh','environment':'fermi'},'email':'fixture@example.invalid',
}
BASIC='Basic'
ADAPTIVE='Adaptive (Fixed Counts) Binning - NOTE: Wait times may vary'
JOINT='Joint Epoch Fitting'
def inputs(mode):
    f={'Mode':mode,'Source':'Test source','Remote Directory':'/remote/run',
    'Local Directory':'output','Spacecraft File':'spacecraft.fits','Event File':'events.fits',
    'RA (J2000 Deg)':'83.6331','DEC (J2000 Deg)':'22.0145','Radius (Deg)':'10',
    'T0 (MJD)':'55016.58','Period (Days)':'3.90608','Min Time (MET)':'1000',
    'Max Time (MET)':'2000','Min Energy (MeV)':'300','Max Energy (MeV)':'500000',
    'Number of Energy Bins':'8','Partition':'tiny','Cores':'2','Runtime':'2:00:00',
    'Number of Phase Bins':'5','Number of Counts':'3'}
    if mode==JOINT:
        f.update({'T0 (MJD)':'55016.58,55020.50','Period (Days)':'3.90608,3.9061',
                  'Min Time (MET)':'1000,2500','Max Time (MET)':'2000,3500'})
    return f
def files():
    Path('setup.yaml').write_text(yaml.safe_dump(CONFIG))
    events=fits.BinTableHDU.from_columns([
       fits.Column(name='PULSE_PHASE',format='D',array=np.linspace(.03,.97,11)),
       fits.Column(name='ENERGY',format='D',array=[100,400,500,600,700,800,900,1000,1100,1200,500000])
    ],name='EVENTS')
    fits.HDUList([fits.PrimaryHDU(),events]).writeto('events.fits')
def snapshot():
    return {p.name:p.read_bytes() for p in Path('output').glob('*') if p.is_file()}
