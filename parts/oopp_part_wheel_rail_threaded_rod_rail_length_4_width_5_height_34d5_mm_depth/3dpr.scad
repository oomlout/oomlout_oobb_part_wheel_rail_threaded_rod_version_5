$fn = 128;

difference() {
	union() {
		translate(v = [0, 0, 37.0]) {
			rotate(a = [90, 0, 0]) {
				difference() {
					union() {
						translate(v = [-30.0, 0, 0]) {
							rotate(a = [0, 0, 0]) {
								difference() {
									union() {
										translate(v = [0, 0, 0]) {
											rotate(a = [0, 0, 0]) {
												difference() {
													union() {
														translate(v = [-7.0, -37.0, 7]) {
															cube(size = [14, 74, 27.75]);
														}
														translate(v = [0, 37.0, 7]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74, r = 7);
															}
														}
													}
													union() {
														translate(v = [0, 37.1, 32.25]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.5);
															}
														}
														translate(v = [0, 37.1, 0]) {
															rotate(a = [90, 0, 0]) {
																linear_extrude(height = 74.2) {
																	polygon(points = [[-2.873981627969279, 30.25244409287373], [2.873981627969279, 30.25244409287373], [6.069504825211347, 34.85], [-6.069504825211347, 34.85]]);
																}
															}
														}
														translate(v = [0, 37.1, 22.5]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.25);
															}
														}
														translate(v = [-7.1, -30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, -15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, 0.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, 15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, 30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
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
														translate(v = [-3.2, -0.1, 0]) {
															cube(size = [6.4, 2.3000000000000003, 3.2]);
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
						translate(v = [30.0, 0, 0]) {
							rotate(a = [0, 0, 0]) {
								difference() {
									union() {
										translate(v = [0, 0, 0]) {
											rotate(a = [0, 0, 0]) {
												difference() {
													union() {
														translate(v = [-7.0, -37.0, 7]) {
															cube(size = [14, 74, 27.75]);
														}
														translate(v = [0, 37.0, 7]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74, r = 7);
															}
														}
													}
													union() {
														translate(v = [0, 37.1, 32.25]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.5);
															}
														}
														translate(v = [0, 37.1, 0]) {
															rotate(a = [90, 0, 0]) {
																linear_extrude(height = 74.2) {
																	polygon(points = [[-2.873981627969279, 30.25244409287373], [2.873981627969279, 30.25244409287373], [6.069504825211347, 34.85], [-6.069504825211347, 34.85]]);
																}
															}
														}
														translate(v = [0, 37.1, 22.5]) {
															rotate(a = [90, 0, 0]) {
																cylinder(h = 74.2, r = 3.25);
															}
														}
														translate(v = [-7.1, -30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, -15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, 0.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, 15.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
															}
														}
														translate(v = [-7.1, 30.0, 7.5]) {
															rotate(a = [0, 90, 0]) {
																cylinder(h = 14.2, r = 3.25);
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
														translate(v = [-3.2, -0.1, 0]) {
															cube(size = [6.4, 2.3000000000000003, 3.2]);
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
						translate(v = [-23.25, -37.0, 31.75]) {
							cube(size = [46.5, 14, 3]);
						}
					}
					union() {
						translate(v = [-15, -30.0, 31.65]) {
							cylinder(h = 3.2, r = 3.25);
						}
						translate(v = [0, -30.0, 31.65]) {
							cylinder(h = 3.2, r = 3.25);
						}
						translate(v = [15, -30.0, 31.65]) {
							cylinder(h = 3.2, r = 3.25);
						}
					}
				}
			}
		}
	}
	union();
}
