% Base de reglas para el sistema experto.
% Los hechos pueden generarse desde Python a partir de data/components.json.

:- dynamic cpu/9.
:- dynamic motherboard/8.
:- dynamic ram/6.
:- dynamic gpu/7.
:- dynamic storage/5.
:- dynamic psu/6.
:- dynamic case/7.
:- dynamic cooler/6.

compatible_cpu_mb(CPU, MB) :-
    cpu(CPU, _, _, Socket, _, _, _, _, _),
    motherboard(MB, _, _, Socket, _, _, _, _).

compatible_mb_ram(MB, RAM) :-
    motherboard(MB, _, _, _, RamType, MaxRam, _, _),
    ram(RAM, _, _, RamType, Capacity, _),
    Capacity =< MaxRam.

compatible_mb_case(MB, Case) :-
    motherboard(MB, _, _, _, _, _, FormFactor, _),
    case(Case, _, _, SupportedBoards, _, _, _),
    member(FormFactor, SupportedBoards).

compatible_gpu_case(GPU, Case) :-
    gpu(GPU, _, _, _, _, Length, _),
    case(Case, _, _, _, MaxGpuLength, _, _),
    Length =< MaxGpuLength.

compatible_cpu_cooler(CPU, Cooler) :-
    cpu(CPU, _, _, Socket, _, _, Tdp, _, _),
    cooler(Cooler, _, _, Sockets, MaxTdp, _),
    member(Socket, Sockets),
    Tdp =< MaxTdp.

compatible_cooler_case(Cooler, Case) :-
    cooler(Cooler, _, _, _, _, Height),
    case(Case, _, _, _, _, MaxCoolerHeight, _),
    Height =< MaxCoolerHeight.

compatible_storage_mb(Storage, MB) :-
    storage(Storage, _, _, Interface, _),
    motherboard(MB, _, _, _, _, _, _, Interfaces),
    member(Interface, Interfaces).

compatible_psu_case(PSU, Case) :-
    psu(PSU, _, _, _, FormFactor, _),
    case(Case, _, _, _, _, _, PsuFormFactors),
    member(FormFactor, PsuFormFactors).

% --- Fuente ---------------------------------------------------------------
%
% El atomo `none` representa "todavia no hay nada elegido en esa categoria".
% Permite validar la fuente durante la configuracion, antes de que el usuario
% haya elegido CPU o GPU, con los mismos valores por defecto que usa Python.

consumo_cpu(none, 65) :- !.
consumo_cpu(CPU, Tdp) :-
    cpu(CPU, _, _, _, _, _, Tdp, _, _).

consumo_gpu(none, 0) :- !.
consumo_gpu(GPU, Tdp) :-
    gpu(GPU, _, _, _, Tdp, _, _).

% Consumo estimado del sistema, con 20% de margen.
% Debe coincidir exactamente con ExpertEngine.required_wattage de
% src/expert_engine.py. La paridad se verifica en tests/test_prolog_parity.py.
potencia_requerida(CPU, GPU, Required) :-
    consumo_cpu(CPU, CpuTdp),
    consumo_gpu(GPU, GpuTdp),
    Required is ceil((CpuTdp + GpuTdp + 80) * 1.2).

% La potencia depende de CPU y GPU; el conector, solo de la GPU.
psu_suficiente(CPU, GPU, PSU) :-
    potencia_requerida(CPU, GPU, Required),
    psu(PSU, _, _, Wattage, _, _),
    Wattage >= Required.

psu_conector_ok(GPU, PSU) :-
    gpu(GPU, _, _, _, _, _, Connector),
    psu(PSU, _, _, _, _, Connectors),
    member(Connector, Connectors).

compatible_cpu_gpu_psu(CPU, GPU, PSU) :-
    psu_suficiente(CPU, GPU, PSU),
    psu_conector_ok(GPU, PSU).

% --- Configuracion completa -----------------------------------------------

configuracion_valida(CPU, MB, RAM, GPU, Storage, PSU, Case, Cooler) :-
    compatible_cpu_mb(CPU, MB),
    compatible_mb_ram(MB, RAM),
    compatible_storage_mb(Storage, MB),
    compatible_mb_case(MB, Case),
    compatible_gpu_case(GPU, Case),
    compatible_cpu_gpu_psu(CPU, GPU, PSU),
    compatible_psu_case(PSU, Case),
    compatible_cpu_cooler(CPU, Cooler),
    compatible_cooler_case(Cooler, Case).
