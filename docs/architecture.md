# System Architecture

## Overview

The system is divided into hardware, embedded firmware, and host
software. Each component has a distinct responsibility to support
independent development, testing, and maintenance.

## 1. Hardware

- Beam specimen and mechanical testing apparatus
- Sensors for measuring applied force and beam deformation
- Signal conditioning and analog-to-digital conversion
- Microcontroller for sensor interfacing

## 2. Firmware

- Sensor initialization and sampling
- Sensor calibration and digital filtering
- Measurement timestamping
- Communication with the host computer

## 3. Host Software

### Mechanics

Computes theoretical beam properties, support reactions, shear forces,
bending moments, stresses, and deflections.

### Acquisition

Receives, validates, and records experimental measurements from
the embedded system.

### Analysis

Processes experimental measurements, performs regression, estimates
material properties, and compares experimental and theoretical results.

### Visualization and Reporting

Generates diagrams, plots, CSV files, and analysis summaries.

## 4. Design Principles

- Separate theoretical calculations from experimental data acquisition
- Use SI units internally for engineering calculations
- Validate data at component boundaries
- Minimize dependencies between modules
- Support independent testing of hardware and software
- Retain raw experimental measurements for reproducibility