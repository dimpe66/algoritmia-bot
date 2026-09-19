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

% Hechos auxiliares: lo que no entra en las aridades de arriba.
:- dynamic cpu_scores/3.
:- dynamic storage_capacidad/2.
:- dynamic gpu_vram/2.
:- dynamic perfil_uso/5.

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


% ===========================================================================
% Explicacion de incompatibilidades
% ===========================================================================
%
% por_que_incompatible(+Par, -Atributo, -Requerido, -Disponible)
%
% El Par dice que dos componentes se estan comparando. Por backtracking devuelve
% TODOS los motivos: una RAM puede fallar por tipo y por capacidad a la vez.
% Si la meta falla, es porque los componentes son compatibles.
%
% La gracia es que el motivo no esta escrito en ningun lado: sale de la misma
% condicion que decide la compatibilidad, negada.

por_que_incompatible(cpu_mb(CPU, MB), socket, SocketCPU, SocketMB) :-
    cpu(CPU, _, _, SocketCPU, _, _, _, _, _),
    motherboard(MB, _, _, SocketMB, _, _, _, _),
    SocketCPU \== SocketMB.

por_que_incompatible(mb_ram(MB, RAM), tipo_de_ram, TipoRAM, TipoMB) :-
    motherboard(MB, _, _, _, TipoMB, _, _, _),
    ram(RAM, _, _, TipoRAM, _, _),
    TipoRAM \== TipoMB.

por_que_incompatible(mb_ram(MB, RAM), capacidad_de_ram, Capacidad, MaximoSoportado) :-
    motherboard(MB, _, _, _, _, MaximoSoportado, _, _),
    ram(RAM, _, _, _, Capacidad, _),
    Capacidad > MaximoSoportado.

por_que_incompatible(storage_mb(Storage, MB), interfaz, Interfaz, Soportadas) :-
    storage(Storage, _, _, Interfaz, _),
    motherboard(MB, _, _, _, _, _, _, Soportadas),
    \+ member(Interfaz, Soportadas).

por_que_incompatible(mb_case(MB, Case), formato_de_placa, FormFactor, Soportados) :-
    motherboard(MB, _, _, _, _, _, FormFactor, _),
    case(Case, _, _, Soportados, _, _, _),
    \+ member(FormFactor, Soportados).

por_que_incompatible(gpu_case(GPU, Case), largo_de_gpu, Largo, MaximoLargo) :-
    gpu(GPU, _, _, _, _, Largo, _),
    case(Case, _, _, _, MaximoLargo, _, _),
    Largo > MaximoLargo.

por_que_incompatible(cpu_cooler(CPU, Cooler), socket_del_cooler, SocketCPU, Soportados) :-
    cpu(CPU, _, _, SocketCPU, _, _, _, _, _),
    cooler(Cooler, _, _, Soportados, _, _),
    \+ member(SocketCPU, Soportados).

por_que_incompatible(cpu_cooler(CPU, Cooler), disipacion, Tdp, MaximoTdp) :-
    cpu(CPU, _, _, _, _, _, Tdp, _, _),
    cooler(Cooler, _, _, _, MaximoTdp, _),
    Tdp > MaximoTdp.

por_que_incompatible(cooler_case(Cooler, Case), altura_del_cooler, Altura, MaximaAltura) :-
    cooler(Cooler, _, _, _, _, Altura),
    case(Case, _, _, _, _, MaximaAltura, _),
    Altura > MaximaAltura.

por_que_incompatible(psu_potencia(CPU, GPU, PSU), potencia, Requerida, Disponible) :-
    potencia_requerida(CPU, GPU, Requerida),
    psu(PSU, _, _, Disponible, _, _),
    Disponible < Requerida.

por_que_incompatible(gpu_psu(GPU, PSU), conector, Conector, Ofrecidos) :-
    gpu(GPU, _, _, _, _, _, Conector),
    psu(PSU, _, _, _, _, Ofrecidos),
    \+ member(Conector, Ofrecidos).

por_que_incompatible(psu_case(PSU, Case), formato_de_fuente, Formato, Soportados) :-
    psu(PSU, _, _, _, Formato, _),
    case(Case, _, _, _, _, _, Soportados),
    \+ member(Formato, Soportados).


% ===========================================================================
% Adecuacion al uso
% ===========================================================================
%
% Los umbrales son datos: perfil_uso/5 se genera desde Python igual que los
% componentes. Las reglas que deciden viven aca.
%
% Compatibilidad y adecuacion son cosas distintas: una GT 1030 es perfectamente
% compatible con todo y aun asi no alcanza para jugar.

gpu_requerida(Uso) :-
    perfil_uso(Uso, _, MinimoGpu, _, _),
    MinimoGpu > 0.

adecuado_cpu(Uso, CPU) :-
    perfil_uso(Uso, Minimo, _, _, _),
    cpu_scores(CPU, _, Productividad),
    Productividad >= Minimo.

adecuado_ram(Uso, RAM) :-
    perfil_uso(Uso, _, _, Minimo, _),
    ram(RAM, _, _, _, Capacidad, _),
    Capacidad >= Minimo.

adecuado_storage(Uso, Storage) :-
    perfil_uso(Uso, _, _, _, Minimo),
    storage_capacidad(Storage, Capacidad),
    Capacidad >= Minimo.

adecuado_gpu(Uso, GPU) :-
    perfil_uso(Uso, _, Minimo, _, _),
    gpu(GPU, _, _, Score, _, _, _),
    Score >= Minimo.

% Mismo patron que la incompatibilidad: el motivo sale de negar la condicion.
por_que_inadecuado(cpu_para(Uso, CPU), score_de_productividad, Tiene, Minimo) :-
    perfil_uso(Uso, Minimo, _, _, _),
    cpu_scores(CPU, _, Tiene),
    Tiene < Minimo.

por_que_inadecuado(ram_para(Uso, RAM), capacidad, Tiene, Minimo) :-
    perfil_uso(Uso, _, _, Minimo, _),
    ram(RAM, _, _, _, Tiene, _),
    Tiene < Minimo.

por_que_inadecuado(storage_para(Uso, Storage), capacidad, Tiene, Minimo) :-
    perfil_uso(Uso, _, _, _, Minimo),
    storage_capacidad(Storage, Tiene),
    Tiene < Minimo.

por_que_inadecuado(gpu_para(Uso, GPU), score, Tiene, Minimo) :-
    perfil_uso(Uso, _, Minimo, _, _),
    Minimo > 0,
    gpu(GPU, _, _, Tiene, _, _, _),
    Tiene < Minimo.

% Una configuracion es adecuada si cada pieza llega al minimo del uso, y la GPU
% solo se exige cuando ese uso realmente la necesita.
adecuada_para(Uso, CPU, RAM, Storage, GPU) :-
    adecuado_cpu(Uso, CPU),
    adecuado_ram(Uso, RAM),
    adecuado_storage(Uso, Storage),
    (   gpu_requerida(Uso)
    ->  adecuado_gpu(Uso, GPU)
    ;   true
    ).
