$fn = 128;

difference() {
	union() {
		translate(v = [0, 0, 0]) {
			rotate(a = [0, 0, 0]) {
				difference() {
					union() {
						translate(v = [-32.0, 0, 0]) {
							rotate(a = [0, 0, 0]) {
								difference() {
									union() {
										translate(v = [0, 0, 0]) {
											rotate(a = [0, 0, 0]) {
												difference() {
													union() {
														translate(v = [-7.0, -37.0, 7]) {
															cube(size = [14, 74, 27.5]);
														}
														translate(v = [0, 37.0, 7]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74, r = 7);
															}
														}
													}
													union() {
														translate(v = [0, 37.1, 32.0]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.5);
															}
														}
														translate(v = [0, 37.1, 0]) {
															rotate(a = [90, 0, 0]) {
																linear_extrude(height = 74.2) {
																	polygon(points = [[-2.873981627969279, 30.00244409287373], [2.873981627969279, 30.00244409287373], [6.069504825211347, 34.6], [-6.069504825211347, 34.6]]);
																}
															}
														}
														translate(v = [0, 37.1, 22.5]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.0);
															}
														}
														translate(v = [-7.1, -30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, -15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, 0.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, 15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, 30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
													}
												}
											}
										}
										translate(v = [0, 37.0, 15]) {
											rotate(a = [0, 0, 180]) {
												difference() {
													union() {
														translate(v = [-3.0, 0, 0]) {
															rotate(a = [90, 0, 90]) {
																linear_extrude(height = 6) {
																	polygon(points = [[-2, 1], [2, 1], [2, 3], [0, 3]]);
																}
															}
														}
													}
													union();
												}
											}
										}
									}
									union() {
										translate(v = [0, -37.0, 15]) {
											rotate(a = [0, 0, 0]) {
												difference() {
													union() {
														translate(v = [-3.0, -0.1, 0]) {
															cube(size = [6, 2.1, 3]);
														}
													}
													union();
												}
											}
										}
									}
								}
							}
						}
						translate(v = [32.0, 0, 0]) {
							rotate(a = [0, 0, 0]) {
								difference() {
									union() {
										translate(v = [0, 0, 0]) {
											rotate(a = [0, 0, 0]) {
												difference() {
													union() {
														translate(v = [-7.0, -37.0, 7]) {
															cube(size = [14, 74, 27.5]);
														}
														translate(v = [0, 37.0, 7]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74, r = 7);
															}
														}
													}
													union() {
														translate(v = [0, 37.1, 32.0]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.5);
															}
														}
														translate(v = [0, 37.1, 0]) {
															rotate(a = [90, 0, 0]) {
																linear_extrude(height = 74.2) {
																	polygon(points = [[-2.873981627969279, 30.00244409287373], [2.873981627969279, 30.00244409287373], [6.069504825211347, 34.6], [-6.069504825211347, 34.6]]);
																}
															}
														}
														translate(v = [0, 37.1, 22.5]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.0);
															}
														}
														translate(v = [-7.1, -30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, -15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, 0.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, 15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
														translate(v = [-7.1, 30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.0);
															}
														}
													}
												}
											}
										}
										translate(v = [0, 37.0, 15]) {
											rotate(a = [0, 0, 180]) {
												difference() {
													union() {
														translate(v = [-3.0, 0, 0]) {
															rotate(a = [90, 0, 90]) {
																linear_extrude(height = 6) {
																	polygon(points = [[-2, 1], [2, 1], [2, 3], [0, 3]]);
																}
															}
														}
													}
													union();
												}
											}
										}
									}
									union() {
										translate(v = [0, -37.0, 15]) {
											rotate(a = [0, 0, 0]) {
												difference() {
													union() {
														translate(v = [-3.0, -0.1, 0]) {
															cube(size = [6, 2.1, 3]);
														}
													}
													union();
												}
											}
										}
									}
								}
							}
						}
						translate(v = [-25.25, -37.0, 31.5]) {
							cube(size = [50.5, 14, 3]);
						}
					}
					union() {
						translate(v = [-15, -30.0, 31.4]) {
							cylinder(h = 3.2, r = 3.0);
						}
						translate(v = [0, -30.0, 31.4]) {
							cylinder(h = 3.2, r = 3.0);
						}
						translate(v = [15, -30.0, 31.4]) {
							cylinder(h = 3.2, r = 3.0);
						}
					}
				}
			}
		}
	}
	union();
}
