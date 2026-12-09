Images are organized within sub-directories either following original
project OR their harmonized interface.

- bids    
   bids-apps.  See [https://bids-apps.neuroimaging.io][]
- repronim
   containers from [Reproducible Neuroimaging (ReproNim)](http://repronim.org) project
- nwb
   tools for [Neurodata Without Borders (NWB)](https://nwb.org), e.g.
   [NeuroConv](https://neuroconv.readthedocs.io)
- spikeinterface
   spike sorters, as packaged for [SpikeInterface](https://spikeinterface.readthedocs.io)
   ([https://hub.docker.com/u/spikeinterface][]).  Could be passed to
   `run_sorter(..., singularity_image=PATH)`.  Most need a GPU:
   set `SINGULARITY_NV=1` when running them.
- aind
   images of the [AIND ephys pipeline](https://github.com/AllenNeuralDynamics/aind-ephys-pipeline)
   of Allen Institute for Neural Dynamics
