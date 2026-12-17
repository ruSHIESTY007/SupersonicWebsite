# Supersonic Compressible Flow Relations 
# Written by    : Rushyendranath Reddy Nalamalapu
# Institution   : Georgia Institute of Technology

# DELIVERABLES
# 1. Implementation of Normal Shock Relations
# 2. Implementation of Oblique Shock Relations
# 3. Implement Prandtl-Meyer Expansion Relations
# 4. Model Compressible Flow Over Supersonic Airfoil
# 5. Model Lift and Drag Coefficients Over Supersonic Airfoil

# KEY FUNCTIONS
# DELIVERABLE 1
# > normal_shock()              DELIVERABLE 1
# > oblique_shock()             DELIVERABLE 2a
# >>> oblique_shock_angle()     DELIVERABLE 2b


# - AoA          : Angle of attack [deg]
# - flagAirfoil  : Flag for loading/creating airfoil


## NECESSARY IMPORTS
from scipy.optimize import fsolve
import numpy as np

## UNIVERSAL VARIABLE DECLARATION
GAMMA = 1.4                                     # Specific Heat Ratio of Air
R = 287.05
Temperature = 293.15
ANGLE_TOLERANCE = 1e-3                          # [deg] alpha within this of +/- theta/2 counts as equal
#a = np.sqrt(GAMMA * R * Temperature)  # Gas Constant of Air [ Joules/(Kilograms*Kelvin)   ]


def main(mach, temperature, included_angle, alpha):

    speed_of_sound = np.sqrt(GAMMA * R * temperature)
    result = airfoilPressureLiftDrag(included_angle, alpha, mach)

    if isinstance(result, str):
        return {'error': result}
    # Computer speed of sound from temp
    # 2. Call airfoil_pre to get Cp Values
    # 3. Call airfoil_cLcD to get CL and CD
    # 4. Return everything as dictionary

    Cp_AB, Cp_BC, Cp_AD, Cp_DC, CL, CD, shock_angles = result
    shock_angles = shock_angles.tolist()



    return {
        'Cp_AB': round(Cp_AB, 6),
        'Cp_BC': round(Cp_BC, 6),
        'Cp_AD': round(Cp_AD, 6),
        'Cp_DC': round(Cp_DC, 6),
        'CL':    round(CL, 6),
        'CD':    round(CD, 6),
        'speed_of_sound': round(speed_of_sound, 4),
        'shock_angles':   shock_angles,
        'error': None
    }


################################################## DELIVRABLE 1 ##################################################
##                                  [ Implementation of Normal Shock Relations ] 
def normal_shock(M1):

    # Exit Mach Number Calculation
    M2 = ( ( ( (GAMMA - 1) * M1 * M1 ) + 2 ) / ( ( 2 * GAMMA * M1 * M1 ) - (GAMMA - 1) ) )**0.5

    # Static Pressure Ratio Calculation
    pressure_Ratio_STATIC = ( 2 * GAMMA * M1 * M1 - (GAMMA - 1) ) / ( GAMMA + 1 )

    # Static Temperature Ratio Calculation
    temperature_Ratio_STATIC_numerator =  ( ( 2 * GAMMA * M1 * M1 ) - (GAMMA - 1) ) * ( ( (GAMMA - 1) * M1 * M1 ) + 2 )
    temperature_Ratio_STATIC_denominator = (GAMMA + 1)**2 * (M1 * M1)
    temperature_Ratio_STATIC = temperature_Ratio_STATIC_numerator / temperature_Ratio_STATIC_denominator

    # Density Ratio Calculation
    density_Ratio = ( (GAMMA + 1) * M1 * M1 ) / ( ( (GAMMA - 1) * M1 * M1 ) + 2 )

    # Function Return
    return M2, pressure_Ratio_STATIC, density_Ratio, temperature_Ratio_STATIC


# Test Cases for Deliverable 1
# solutionSet = [2, 2.5, 4, 5]
# for i in range(0,4):
#     print(normal_shock(solutionSet[i]))


################################################## DELIVERABLE 2 ##################################################
##                                  [ Implementation of Oblique Shock Angle Relations ] 




##  DELIVERABLE 2a
def oblique_shock_angle(theta, M1):

    # Degrees to Radians Conversion
    radians = np.deg2rad(theta)

    ## Analytical Solution Solver
    # Lambda Variable
    lambda_Term1 = ( M1**2 - 1 )**2
    lambda_Term2 = ( 1 + ( (GAMMA - 1) * M1**2 / 2) )
    lambda_Term3 = ( 1 + ( (GAMMA + 1) * M1**2 / 2) )
    lambda_CHECK = lambda_Term1 - ( 3 * lambda_Term2 * lambda_Term3 * (np.tan(radians))**2 )

    # Solution Existense Validaiton
    if (lambda_CHECK < 0):

        # IF invalid return FALSE
        valid = False
        return valid, -1, -1
    else:

        # IF valid return TRUE
        valid = True

    # FINALIZED LAMBDA
    lambda_Var = lambda_CHECK**0.5

    # Chi Variable
    chi_Term1 = ( M1**2 - 1 )**3
    chi_Term2 = lambda_Term2
    chi_Term3 = ( lambda_Term2 + ( (GAMMA + 1) * M1**4 / 4 ) )

    # FINALIZED CHI
    chi_Var   = ( chi_Term1 - ( 9 * chi_Term2 * chi_Term3 * (np.tan(radians))**2 ) ) / (lambda_Var**3)

    # Beta Variable
    # Weak and Strong Solution
    beta_Numerator_Weak = (M1**2 - 1 + ( 2 * lambda_Var * np.cos( (8 * np.pi - np.arccos(chi_Var))/3) ) )
    beta_Numerator_Strong = (M1**2 - 1 + ( 2 * lambda_Var * np.cos(-np.arccos(chi_Var)/3) ) )
    beta_Denominator = 3 * (lambda_Term2) * np.tan(radians)

    # FINALIZED BETA ANGLE STRONG AND WEAK
    beta_Strong_Solution = np.arctan(beta_Numerator_Strong/beta_Denominator)
    beta_Weak_Solution = np.arctan(beta_Numerator_Weak/beta_Denominator)

    # Function Return
    return valid, float(beta_Strong_Solution*180/np.pi), float(beta_Weak_Solution*180/np.pi)




## DELIVERABLE 2b
def oblique_shock(theta, M1):

    # Degrees to Radians Conversion
    radians = np.deg2rad(theta)

    # Validate if solution exists
    beta_Set = oblique_shock_angle(theta, M1)

    if (beta_Set[0]):

        # Solution Exists; Continue Evaluation
        beta = beta_Set[2]
    else:
        # Solution Doesn't Exist; Terminate Program
        return "\t>>ERROR<<\n DETACHED SHOCK; SOLUTION DOES NOT EXIST"

    # Weak Angle Shock Solution
    beta = beta_Set[2]
    
    # Determine Normal Component into Shock
    M1n = M1*np.sin(np.deg2rad(beta))

    # Use Normal Shock Calculations for M1n
    M2n, pressure_Ratio_STATIC, density_Ratio, temperature_Ratio_STATIC = normal_shock(M1n)

    # Convert back from Normal Shock Mach Number to Original Mach number
    M2 = M2n / np.sin(np.deg2rad(beta - theta))

    # Function Return
    return float(M2), float(beta), float(pressure_Ratio_STATIC), float(density_Ratio), float(temperature_Ratio_STATIC)


# Test Case for Deliverable 2
######################################################## PRINT FOR SHOCKWAVES
# print(oblique_shock(5, 1.5))
# print(oblique_shock(5, 2))
# print(oblique_shock(20, 2))
# print(oblique_shock(40, 2))

################################################## DELIVERABLE 3 ##################################################
##                                  [ Implement Prandtl-Meyer Expansion Relations ] 

# Prandtl-Meyer Expansion Formula
def nu(M1):

    nu_Term1 = ( (GAMMA + 1) / (GAMMA - 1) )**0.5
    nu_Term2 = np.arctan( ( ((GAMMA - 1)/(GAMMA + 1)) * (M1**2 - 1) )**0.5 )
    nu_Term3 = np.arctan( ( M1**2 - 1 )**0.5 )
    nu = (nu_Term1 * nu_Term2) - nu_Term3

    return nu

# Prandtl-Meyer Expansion Isentropic Relations
def expansion_fan_M2(theta, M1):
    
    # Determine the angle NU for the incoming Mach Number
    nu1 = nu(M1)

    # Calculate the exit angle NU across the Prandtl-Meyer Expansion
    nu2 = nu1 + np.deg2rad(theta)

    # NU angle solver function 
    def nu_Solver(M2):
        return nu(M2) - nu2
    
    
    # Numerically determine the Mach Number for the angle NU after the expansion bend
    numericalSolution = fsolve(nu_Solver, M1 * 1.5)
    M2 = numericalSolution[0]


    # Isentropic Flow Relations Calculations
    # Temperature Relations
    temperature_Ratio_STATIC = ( 1 + ( (GAMMA - 1) * M1**2 / 2 ) ) / (1 + ( (GAMMA - 1) * M2**2 / 2 ) )

    # Density Relations
    density_Ratio = ( temperature_Ratio_STATIC )**( 1 / (GAMMA - 1))

    # Pressure Relations
    pressure_Ratio_STATIC = ( temperature_Ratio_STATIC )**( GAMMA / (GAMMA - 1))

    # Function Return
    return float(M2), float(pressure_Ratio_STATIC), float(density_Ratio), float(temperature_Ratio_STATIC)

# Test Case for Deliverable 3
######################################################## PRINT FOR EXPANSION FANS
# print(expansion_fan_M2(5, 2)[1])
# print(expansion_fan_M2(10, 2)[1])
# print(expansion_fan_M2(7.5, 3)[1])
# print(expansion_fan_M2(10, 4)[1])
# print("Check PM Values ^^^^^")






################################################## DELIVERABLE 4 ##################################################
##                               [ Model Compressible Flow Over Supersonic Airfoil ]

def airfoil_pres(theta, alpha, M_inf, include_states=False):
    # theta : FULL included wedge angle of the diamond [deg]; each panel is
    #         inclined theta/2 to the chord ("half-wedge"). alpha in [deg].

    ## Constant Declarations
    SPEED_OF_SOUND = 340    # [    meters/second   ]
    DENSITY = 1             # [ kilograms/meters^3 ]
    # Not connected ^^

    # Fundamental Relationships
    CP_CONSTANT_FACTOR = 2 / (GAMMA * M_inf * M_inf)


    # Note use weak shock solutions
    # Shock formation at locations starting from top leading edge and going
    # clockwise from 1 to 6.
    shock_angles = np.zeros(6)
    # Key
    #   (+) :   Positive indicates shock
    #   (-) :   Negative indicates P-M Expansion
    #   (0) :   Zero indicates no special behavior
    
    # Compare alpha to +/- theta/2 with a tolerance instead of exact float
    # equality. A deflection of a few 1e-6 deg is below what the analytic
    # weak-shock (cubic) formula can resolve, so treating alpha = theta/2 +- tiny
    # as cases 2/3 produced NaN errors or a spurious near-zero wave.
    if abs(alpha - theta/2) <= ANGLE_TOLERANCE:
        # Case 1 Single Shock Below Airfoil only
        condition = 1
    elif abs(alpha + theta/2) <= ANGLE_TOLERANCE:
        condition = 4 # Mirror of case 1 with shock on top and nothing below
    elif -theta/2 < alpha < theta/2:
        # Case 2 Same as 0 AoA Condition
        # Shocks on both surfaces
        condition = 2
    elif alpha > theta/2:
        # Case 3 Single Shock Below Airfoil with  PM Expansion Above.
        condition = 3
    else: # alpha < -theta/2
        condition = 5
        # Case where alpha is super negative
    
    match condition:


        ## Half-Wedge EQUAL to Angle of Attack
        case 1:


            ### Calculate Flow Properties of Supersonic Airfoil


            ## It is known no unique behavior above Airfoil (N/A)
            deflection_angle_AB = 0

            mach_Number_AB          = M_inf
            pressure_Ratio_AB       = 1
            density_Ratio_AB        = 1
            temperature_Ratio_AB    = 1


            ## Determine Values across Bottom of Entry Next
            # Determine Deflection Angle Below Airfoil ( Oblique Shock AD )
            deflection_angle_AD = alpha + theta/2

            # Validate and Store Values across Oblique Shock AD
            solution_Check_AD = oblique_shock(deflection_angle_AD, M_inf)
            if (isinstance(solution_Check_AD, str)):
                # Solution is INVALID. Terminate and notify user!
                return "\t>>ERROR<<\n DETACHED AT AD; SOLUTION DOES NOT EXIST"
            else:
                # Solution is valid continue
                mach_Number_AD          = solution_Check_AD[0]
                shock_Angle_AD          = solution_Check_AD[1] #return this value in array
                pressure_Ratio_AD       = solution_Check_AD[2]
                density_Ratio_AD        = solution_Check_AD[3]
                temperature_Ratio_AD    = solution_Check_AD[4]
                # Store shock angles (Everything else will be PM or nothing)
                shock_angles[2] = shock_Angle_AD
                shock_angles[5] = shock_Angle_AD


            ## Determine Prandtl-Meyer Expansions Isentropic Relations
            # Expansions Above Airfoil BC
            solution_Set_BC = expansion_fan_M2(theta, mach_Number_AB)

            # Length BC Values
            mach_Number_BC              = solution_Set_BC[0]
            pressure_Ratio_BC           = solution_Set_BC[1]
            density_Ratio_BC            = solution_Set_BC[2]
            temperature_Ratio_BC        = solution_Set_BC[3]

            # PM Angle
            shock_angles[1] = -theta
        
            # Expansions Below Airfoil DC
            solution_Set_DC = expansion_fan_M2(theta, mach_Number_AD)

            # Length DC Values
            mach_Number_DC              = solution_Set_DC[0]
            pressure_Ratio_DC           = solution_Set_DC[1]
            density_Ratio_DC            = solution_Set_DC[2]
            temperature_Ratio_DC        = solution_Set_DC[3]

            # PM Angle
            shock_angles[4] = -theta
            


        ## Half-Wedge GREATER than Angle of Attack ( Oblique Shock )
        case 2:

            ### Calculate Flow Properties of Supersonic Airfoil
            
            ## Determine Values across Top of Entry First
            # Determine Deflection Angle Above Airfoil ( Oblique Shock AB )
            deflection_angle_AB = theta/2 - alpha

            # Validate and Store Values across Olique Shock AB
            solution_Check_AB = oblique_shock(deflection_angle_AB, M_inf)
            if (isinstance(solution_Check_AB, str)):
                # Solution is INVALID. Terminate and notify user!
                return "\t>>ERROR<<\n DETACHED SHOCK AT AB; SOLUTION DOES NOT EXIST"
            else:
                # Solution is valid continue
                mach_Number_AB          = solution_Check_AB[0]
                shock_Angle_AB          = solution_Check_AB[1]
                pressure_Ratio_AB       = solution_Check_AB[2]
                density_Ratio_AB        = solution_Check_AB[3]
                temperature_Ratio_AB    = solution_Check_AB[4]

                # Shock Angle at top leading edge
                shock_angles[0] = shock_Angle_AB
                shock_angles[3] = shock_Angle_AB



            ## Determine Values across Bottom of Entry Next
            # Determine Deflection Angle Below Airfoil ( Oblique Shock AD )
            deflection_angle_AD = alpha + theta/2

            # Validate and Store Values across Oblique Shock AD
            solution_Check_AD = oblique_shock(deflection_angle_AD, M_inf)
            if (isinstance(solution_Check_AD, str)):
                # Solution is INVALID. Terminate and notify user!
                return "\t>>ERROR<<\n DETACHED AT AD; SOLUTION DOES NOT EXIST"
            else:
                # Solution is valid continue
                mach_Number_AD          = solution_Check_AD[0]
                shock_Angle_AD          = solution_Check_AD[1]
                pressure_Ratio_AD       = solution_Check_AD[2]
                density_Ratio_AD        = solution_Check_AD[3]
                temperature_Ratio_AD    = solution_Check_AD[4]

                # Shock Angle at bottom leading edge
                shock_angles[5] = shock_Angle_AD
                shock_angles[2] = shock_Angle_AD

            ## Determine Prandtl-Meyer Expansions Isentropic Relations
            # Expansions Above Airfoil BC
            solution_Set_BC = expansion_fan_M2(theta, mach_Number_AB)

            # Length BC Values
            mach_Number_BC              = solution_Set_BC[0]
            pressure_Ratio_BC           = solution_Set_BC[1]
            density_Ratio_BC            = solution_Set_BC[2]
            temperature_Ratio_BC        = solution_Set_BC[3]
        
            # Expansions Below Airfoil DC
            solution_Set_DC = expansion_fan_M2(theta, mach_Number_AD)

            # Length DC Values
            mach_Number_DC              = solution_Set_DC[0]
            pressure_Ratio_DC           = solution_Set_DC[1]
            density_Ratio_DC            = solution_Set_DC[2]
            temperature_Ratio_DC        = solution_Set_DC[3]
            
            #PM Angle
            shock_angles[1] = -theta
            shock_angles[4] = -theta


            
        ## Half-Wedge LOWER than Angle of Attack ( PM Expansion )
        case 3:


            ### Calculate Flow Properties of Supersonic Airfoil

            ## Determine Values across Top of Airfoil First
            
            # Determine Deflection Angle Above Airfoil ( PM Expansion AB )
            deflection_angle_AB = alpha - theta/2

            # Validate and Store Values across Prandtl-Meyer Expansion AB
            solution_Set_AB = expansion_fan_M2(deflection_angle_AB, M_inf)

            mach_Number_AB          = solution_Set_AB[0]
            pressure_Ratio_AB       = solution_Set_AB[1]
            density_Ratio_AB        = solution_Set_AB[2]
            temperature_Ratio_AB    = solution_Set_AB[3]

            # Non simple PM angles
            shock_angles[0] = -abs(deflection_angle_AB)
            shock_angles[3] = -abs(deflection_angle_AB)


            ## Determine Values across Bottom of Entry Next
            # Determine Deflection Angle Below Airfoil ( Oblique Shock AD )
            deflection_angle_AD = alpha + theta/2

            # Validate and Store Values across Oblique Shock AD
            solution_Check_AD = oblique_shock(deflection_angle_AD, M_inf)
            if (isinstance(solution_Check_AD, str)):
                # Solution is INVALID. Terminate and notify user!
                return "\t>>ERROR<<\n DETACHED AT AD; SOLUTION DOES NOT EXIST"
            else:
                # Solution is valid continue
                mach_Number_AD          = solution_Check_AD[0]
                shock_Angle_AD          = solution_Check_AD[1]
                pressure_Ratio_AD       = solution_Check_AD[2]
                density_Ratio_AD        = solution_Check_AD[3]
                temperature_Ratio_AD    = solution_Check_AD[4]

                # Shock Angle
                shock_angles[5] = shock_Angle_AD
                shock_angles[2] = shock_Angle_AD


            ## Determine Prandtl-Meyer Expansions Isentropic Relations
            # Expansions Above Airfoil BC
            solution_Set_BC = expansion_fan_M2(theta, mach_Number_AB)

            # Length BC Values
            mach_Number_BC              = solution_Set_BC[0]
            pressure_Ratio_BC           = solution_Set_BC[1]
            density_Ratio_BC            = solution_Set_BC[2]
            temperature_Ratio_BC        = solution_Set_BC[3]

            # PM Angle
            shock_angles[1] = -theta
        
            # Expansions Below Airfoil DC
            solution_Set_DC = expansion_fan_M2(theta, mach_Number_AD)

            # Length DC Values
            mach_Number_DC              = solution_Set_DC[0]
            pressure_Ratio_DC           = solution_Set_DC[1]
            density_Ratio_DC            = solution_Set_DC[2]
            temperature_Ratio_DC        = solution_Set_DC[3]

            #PM Angle
            shock_angles[4] = -theta


        ## Mirror of Case 1 with shock only at above.
        case 4:
        ## Half-Wedge EQUAL to Angle of Attack
        ## Pointing down

            ### Calculate Flow Properties of Supersonic Airfoil


            ## It is known no unique behavior below Airfoil (N/A)
            deflection_angle_AD = 0

            mach_Number_AD          = M_inf
            pressure_Ratio_AD       = 1
            density_Ratio_AD        = 1
            temperature_Ratio_AD    = 1


            ## Determine Values across TOP of Entry Next
            # Determine Deflection Angle Above Airfoil ( Oblique Shock AB )
            deflection_angle_AB = -(alpha - theta/2)

            # Validate and Store Values across Oblique Shock AB

            solution_Check_AB = oblique_shock(deflection_angle_AB, M_inf)
            if (isinstance(solution_Check_AB, str)):
                # Solution is INVALID. Terminate and notify user!
                return "\t>>ERROR<<\n DETACHED AT AB; SOLUTION DOES NOT EXIST"
            else:
                # Solution is valid continue
                mach_Number_AB          = solution_Check_AB[0]
                shock_Angle_AB          = solution_Check_AB[1] #return this value in array
                pressure_Ratio_AB       = solution_Check_AB[2]
                density_Ratio_AB        = solution_Check_AB[3]
                temperature_Ratio_AB    = solution_Check_AB[4]
                # Store shock angles (Everything else will be PM or nothing)
                shock_angles[0] = shock_Angle_AB
                shock_angles[3] = shock_Angle_AB


            ## Determine Prandtl-Meyer Expansions Isentropic Relations
            # Expansions Above Airfoil BC
            solution_Set_BC = expansion_fan_M2(theta, mach_Number_AB)

            # Length BC Values
            mach_Number_BC              = solution_Set_BC[0]
            pressure_Ratio_BC           = solution_Set_BC[1]
            density_Ratio_BC            = solution_Set_BC[2]
            temperature_Ratio_BC        = solution_Set_BC[3]

            # PM Angle
            shock_angles[1] = -theta
        
            # Expansions Below Airfoil DC
            solution_Set_DC = expansion_fan_M2(theta, mach_Number_AD)

            # Length DC Values
            mach_Number_DC              = solution_Set_DC[0]
            pressure_Ratio_DC           = solution_Set_DC[1]
            density_Ratio_DC            = solution_Set_DC[2]
            temperature_Ratio_DC        = solution_Set_DC[3]

            # PM Angle
            shock_angles[4] = -theta



        ## Case where the angle is supa negative
        case 5:
        ## Half-Wedge LOWER than Angle of Attack ( PM Expansion )


            ### Calculate Flow Properties of Supersonic Airfoil

            ## Determine Values across Bottom of Airfoil First
            
            # Determine Deflection Angle Below Airfoil ( PM Expansion AD )
            deflection_angle_AD = -alpha - theta/2

            # Validate and Store Values across Prandtl-Meyer Expansion AD
            solution_Set_AD = expansion_fan_M2(deflection_angle_AD, M_inf)

            mach_Number_AD          = solution_Set_AD[0]
            pressure_Ratio_AD       = solution_Set_AD[1]
            density_Ratio_AD        = solution_Set_AD[2]
            temperature_Ratio_AD    = solution_Set_AD[3]

            # Non simple PM angles
            shock_angles[2] = -abs(deflection_angle_AD)
            shock_angles[5] = -abs(deflection_angle_AD)


            ## Determine Values across TOP of Entry Next
            # Determine Deflection Angle Above Airfoil ( Oblique Shock AB )
            deflection_angle_AB = theta/2 - alpha

            # Validate and Store Values across Oblique Shock AB
            solution_Check_AB = oblique_shock(deflection_angle_AB, M_inf)
            if (isinstance(solution_Check_AB, str)):
                # Solution is INVALID. Terminate and notify user!
                return "\t>>ERROR<<\n DETACHED AT AB; SOLUTION DOES NOT EXIST"
            else:
                # Solution is valid continue
                mach_Number_AB          = solution_Check_AB[0]
                shock_Angle_AB          = solution_Check_AB[1]
                pressure_Ratio_AB       = solution_Check_AB[2]
                density_Ratio_AB        = solution_Check_AB[3]
                temperature_Ratio_AB    = solution_Check_AB[4]

                # Shock Angle
                shock_angles[0] = shock_Angle_AB
                shock_angles[3] = shock_Angle_AB


            ## Determine Prandtl-Meyer Expansions Isentropic Relations
            # Expansions Above Airfoil BC
            solution_Set_BC = expansion_fan_M2(theta, mach_Number_AB)

            # Length BC Values
            mach_Number_BC              = solution_Set_BC[0]
            pressure_Ratio_BC           = solution_Set_BC[1]
            density_Ratio_BC            = solution_Set_BC[2]
            temperature_Ratio_BC        = solution_Set_BC[3]

            # PM Angle
            shock_angles[1] = -theta
        
            # Expansions Below Airfoil DC
            solution_Set_DC = expansion_fan_M2(theta, mach_Number_AD)

            # Length DC Values
            mach_Number_DC              = solution_Set_DC[0]
            pressure_Ratio_DC           = solution_Set_DC[1]
            density_Ratio_DC            = solution_Set_DC[2]
            temperature_Ratio_DC        = solution_Set_DC[3]

            #PM Angle
            shock_angles[4] = -theta



        case _:  # Default case (like "default:" in C)
            ## THIS SHOULD NEVER BE REACHED
            return "Bro what?"


    ### Calculate Aerodynamic Coefficients Around Supersonic Airfoil

    ## Calculate Coefficient of Pressures

    # Coefficient of Pressure Above Airfoil AB
    Cp_AB = CP_CONSTANT_FACTOR * (pressure_Ratio_AB - 1)

    # Coefficient of Pressure Below Airfoil AD
    Cp_AD = CP_CONSTANT_FACTOR * (pressure_Ratio_AD - 1)

    # Coefficient of Pressure Above Airfoil BC
    Cp_BC = CP_CONSTANT_FACTOR * ( (pressure_Ratio_AB * pressure_Ratio_BC) - 1 )

    # Coeficient of Pressure Below Airfoil DC
    Cp_DC = CP_CONSTANT_FACTOR * ( (pressure_Ratio_AD * pressure_Ratio_DC) - 1 )

    ## Function Return
    if include_states:
        states = {}
        for name, mach, pressure, cp in [
            ("AB", mach_Number_AB, pressure_Ratio_AB, Cp_AB),
            ("BC", mach_Number_BC, pressure_Ratio_AB * pressure_Ratio_BC, Cp_BC),
            ("AD", mach_Number_AD, pressure_Ratio_AD, Cp_AD),
            ("DC", mach_Number_DC, pressure_Ratio_AD * pressure_Ratio_DC, Cp_DC),
        ]:
            states[name] = {"mach": float(mach), "pressure_ratio": float(pressure), "cp": float(cp)}
        return Cp_AB, Cp_BC, Cp_AD, Cp_DC, shock_angles, states
    return Cp_AB, Cp_BC, Cp_AD, Cp_DC, shock_angles


################################################## DELIVERABLE 5 ##################################################
##                          [ Model Lift and Drag Coefficients Over Supersonic Airfoil ]

def airfoil_cLcD(included_angle, alpha, M, Cp_Solutions=None):

    # Store Solutions to given Airfoil
    # Callers that already ran airfoil_pres for these inputs pass its result
    # in, so the flow field is not solved a second time.
    if Cp_Solutions is None:
        Cp_Solutions = airfoil_pres(included_angle, alpha, M)
    Cp_AB = Cp_Solutions[0]
    Cp_BC = Cp_Solutions[1]
    Cp_AD = Cp_Solutions[2]
    Cp_DC = Cp_Solutions[3]
    Shock_angles = Cp_Solutions[4]

    # # Determine the use case
    # if (alpha == 0):

    #     # If angle of attack is zero, no lift is generated
    #     CL = 0

    #     # Need to calculate Drag
    #     CD =    (Cp_AD - np.abs(Cp_BC)) * np.sin( np.deg2rad(alpha + included_angle/2) ) + (-np.abs(Cp_DC) + Cp_AB) * np.sin( np.deg2rad(included_angle/2 - alpha) )
    # else:

    CL = (Cp_AD - Cp_BC) * np.cos( np.deg2rad(alpha + included_angle/2) ) + (Cp_DC - Cp_AB) * np.cos( np.deg2rad(included_angle/2 - alpha) )

    # CD = (Cp_AD - np.abs(Cp_BC)) * np.sin( np.deg2rad(alpha + included_angle/2) ) + (Cp_AB - np.abs(Cp_DC)) * np.sin( np.deg2rad(included_angle/2 - alpha) )
    
    CD = (Cp_AD - Cp_BC) * np.sin( np.deg2rad(alpha + included_angle/2) ) + (Cp_AB - Cp_DC) * np.sin( np.deg2rad(included_angle/2 - alpha) )

    # Each panel's force is Cp * panel length, and the coefficients are per unit
    # chord. All four panels have length / chord = 0.5 / cos(half angle).
    panel_length = 0.5 / np.cos( np.deg2rad(included_angle/2) )

    return float(CL * panel_length), float(CD * panel_length)

    
def airfoilPressureLiftDrag(included_angle, alpha, mach):

    # Call airfoil_pres
    pres_result = airfoil_pres(included_angle, alpha, mach)

    # Check if error occurs
    if isinstance(pres_result, str):
        return pres_result

    Cp_AB, Cp_BC, Cp_AD, Cp_DC, shock_angles = pres_result
    
    # Call airfoil_cLcD second
    CL, CD = airfoil_cLcD(included_angle, alpha, mach, pres_result)
    
    return Cp_AB, Cp_BC, Cp_AD, Cp_DC, CL, CD, shock_angles




if __name__ == '__main__':

    # Imported here, not at module level: matplotlib is only needed for these
    # standalone plots, and loading it made every server start ~0.5 s slower.
    import matplotlib.pyplot as plt

    # Personalized Test Cases
        ## DELIVERABLE 4 TEST CASES
    # for i in range(4):
    #     # print(i + 5)
    #     print(airfoil_pres(12, i + 5, 2))

    # print('\n')
    # for i in range(4):
    #     # print(i + 2)
    #     print(airfoil_pres(8, 5, i + 2))








    ## AI was used below to assist with formatting the plots

    alphas = []
    CL_values = []
    CD_values = []
    for i in range(11):
        CL, CD = airfoil_cLcD(12, i, 2)
        alphas.append(i)
        CL_values.append(CL)
        CD_values.append(CD)
        

    # plt.figure(figsize=(8, 5)) # Optional: Adjust figure size

    # Plot CL vs alpha
    plt.plot(alphas, CL_values, label='CL vs Alpha', marker='o', linestyle='-')

    # Plot CD vs alpha on the same graph
    plt.plot(alphas, CD_values, label='CD vs Alpha', marker='x', linestyle='--')

    # 4. Add labels, title, and a legend
    plt.xlabel("Alpha (angle of attack)")
    plt.ylabel("Coefficient Value")
    plt.title("CL and CD vs Alpha for Mach 2 at 12 Degree Wedge")
    plt.legend() # Automatically adds a legend with the labels defined in plt.plot()
    plt.grid(True) # Optional: Add a grid

    # 5. Display the plot
    plt.show()


    alphas = []
    CL_values = []
    CD_values = []
    for i in range(11):
        CL, CD = airfoil_cLcD(12, i, 4)
        alphas.append(i)
        CL_values.append(CL)
        CD_values.append(CD)
        

    # plt.figure(figsize=(8, 5)) # Optional: Adjust figure size

    # Plot CL vs alpha
    plt.plot(alphas, CL_values, label='CL vs Alpha', marker='o', linestyle='-')

    # Plot CD vs alpha on the same graph
    plt.plot(alphas, CD_values, label='CD vs Alpha', marker='x', linestyle='--')

    # 4. Add labels, title, and a legend
    plt.xlabel("Alpha (angle of attack)")
    plt.ylabel("Coefficient Value")
    plt.title("CL and CD vs Alpha for Mach 4 at 12 Degree Wedge")
    plt.legend() # Automatically adds a legend with the labels defined in plt.plot()
    plt.grid(True) # Optional: Add a grid

    plt.show()
    # Personalized Test Cases
    print(main(2, 293.15, 6, 5))
    