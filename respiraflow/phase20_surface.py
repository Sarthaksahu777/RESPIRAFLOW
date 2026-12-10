"""Headless VTK surface reconstruction in the installed Slicer runtime."""
import sys

import numpy as np
from vtkmodules.util.numpy_support import numpy_to_vtk, vtk_to_numpy
from vtkmodules.vtkCommonDataModel import vtkImageData
from vtkmodules.vtkFiltersCore import vtkFlyingEdges3D, vtkPolyDataNormals, vtkWindowedSincPolyDataFilter


def main():
    with np.load(sys.argv[1], allow_pickle=False) as source:
        mask, origin, spacing = (source[key] for key in ('mask','origin','spacing'))
    image = vtkImageData()
    image.SetDimensions(*mask.shape)
    image.SetOrigin(*origin)
    image.SetSpacing(*spacing)
    image.GetPointData().SetScalars(numpy_to_vtk(mask.astype('uint8').ravel(order='F'),deep=True))
    extractor=vtkFlyingEdges3D()
    extractor.SetInputData(image)
    extractor.SetValue(0,.5)
    extractor.Update()
    raw=vtk_to_numpy(extractor.GetOutput().GetPoints().GetData()).copy()
    smooth=vtkWindowedSincPolyDataFilter()
    smooth.SetInputConnection(extractor.GetOutputPort())
    smooth.SetNumberOfIterations(10)
    smooth.SetPassBand(.15)
    smooth.BoundarySmoothingOff()
    smooth.FeatureEdgeSmoothingOff()
    smooth.NonManifoldSmoothingOff()
    smooth.NormalizeCoordinatesOn()
    normals=vtkPolyDataNormals()
    normals.SetInputConnection(smooth.GetOutputPort())
    normals.SplittingOff()
    normals.ConsistencyOn()
    normals.AutoOrientNormalsOn()
    normals.Update()
    surface=normals.GetOutput()
    indices=vtk_to_numpy(surface.GetPolys().GetConnectivityArray())
    offsets=vtk_to_numpy(surface.GetPolys().GetOffsetsArray())
    if not np.all(np.diff(offsets)==3):
        raise ValueError('Expected triangular facets from Flying Edges')
    np.savez_compressed(sys.argv[2],vertices=vtk_to_numpy(surface.GetPoints().GetData()),
                        faces=indices.reshape(-1,3),raw_vertices=raw)


if __name__=='__main__':
    main()
