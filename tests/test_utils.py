'''
Run from the root of the repo with: python -m pytest tests
'''
import glob
import os

import numpy as np
import pytest

import utils.camera as camera
import utils.coordinates as coord
import utils.orientation as orient

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..')
EULERS = np.array([[0., 0., 0.],
                   [.1, .2, .3],
                   [-.5, .4, -2.],
                   [3., -1., 3.]])


def test_euler_quat_roundtrip():
  quats = orient.euler2quat(EULERS)
  assert quats.shape == (4, 4)
  np.testing.assert_allclose(np.linalg.norm(quats, axis=1), 1.)
  np.testing.assert_allclose(orient.quat2euler(quats), EULERS, atol=1e-9)


def test_euler_rot_roundtrip():
  # goes through rot2quat
  rots = orient.euler2rot(EULERS)
  np.testing.assert_allclose(orient.rot2euler(rots), EULERS, atol=1e-9)


@pytest.mark.parametrize('euler', EULERS)
def test_single_matches_batch(euler):
  quat = orient.euler2quat(euler)
  rot = orient.quat2rot(quat)
  assert quat.shape == (4,)
  assert rot.shape == (3, 3)
  np.testing.assert_allclose(rot, orient.rot_matrix(*euler), atol=1e-9)
  np.testing.assert_allclose(orient.rot2quat(rot), quat, atol=1e-9)
  np.testing.assert_allclose(orient.rot2quat(rot[None])[0], quat, atol=1e-9)


def test_geodetic_ecef_roundtrip():
  geodetic = np.array([[37.5, -122.3, 50.], [-10., 20., 1000.]])
  ecef = coord.geodetic2ecef(geodetic)
  back = coord.ecef2geodetic(ecef)
  np.testing.assert_allclose(back[:, :2], geodetic[:, :2], atol=1e-8)
  np.testing.assert_allclose(back[:, 2], geodetic[:, 2], atol=1e-3)


def test_img_from_device():
  # device frame is [forward, right, down], image frame is [right, down]
  pts = np.array([[10., 1., 2.], [20., -4., 1.]])
  expected = np.array([[.1, .2], [-.2, .05]])
  np.testing.assert_allclose(camera.img_from_device(pts), expected)
  single = camera.img_from_device(pts[0])
  assert single.shape == (2,)
  np.testing.assert_allclose(single, expected[0])


def test_img_from_device_behind_camera():
  assert np.isnan(camera.img_from_device(np.array([-10., 1., 2.]))).all()


def test_view_frame_from_road_frame():
  # a point on the road straight ahead is below the center of the image
  extrinsic = camera.get_view_frame_from_road_frame(0., 0., 0., 1.2)
  np.testing.assert_allclose(extrinsic.dot([10., 0., 0., 1.]), [0., 1.2, 10.], atol=1e-9)


def test_altitude_errors():
  from utils.benchmarks import get_altitude_errors
  origin = [-2712470.27794758, -4262442.18438959, 3879912.32221487]
  local = coord.LocalCoord.from_ecef(origin)
  # six passes over the same bit of road, one of which is 6m too low
  downs = [0., 0., 0., 0., 0., 6.]
  segments = [local.ned2ecef(np.array([[2., 2., down]])) for down in downs]
  errors = np.concatenate(get_altitude_errors(segments))
  np.testing.assert_allclose(errors, [-1., -1., -1., -1., -1., 5.], atol=1e-6)


def test_example_segment_orientations():
  segment = glob.glob(os.path.join(ROOT, 'Example_1', '*', '40'))[0]
  quats = np.load(os.path.join(segment, 'global_pose', 'frame_orientations'))
  back = orient.rot2quat(orient.quat2rot(quats))
  # q and -q are the same rotation
  np.testing.assert_allclose(np.abs(np.sum(back * quats, axis=1)), 1., atol=1e-6)
