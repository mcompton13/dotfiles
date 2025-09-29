#!/usr/bin/env python3

import array
import random

def random_chores(number_chores_per_kid: int):
    number_kids = 4
    total_chores = number_chores_per_kid * number_kids
    chore_indexes = list(range(total_chores))

    random.shuffle(chore_indexes)

    divided_chore_indexes = list(divide_chunks(chore_indexes, number_chores_per_kid))

    chore_indexes_assigned_to_kid_number = {}
    for kid_number, kid_chore_indexes in enumerate(divided_chore_indexes):
        kid_display_name = f'Kid {kid_number + 1}'
        # print(f'{kid_display_name}\n  {sorted(kid_chore_indexes)}')
        for chore_index in kid_chore_indexes:
            chore_indexes_assigned_to_kid_number[chore_index] = f'Kid {kid_number + 1}'

    for i, kid_assigned in sorted_dict(chore_indexes_assigned_to_kid_number).items():
        print(f'Chore {i + 1}:\t{kid_assigned}')


def divide_chunks(l: list, chunk_size: int):
   for i in range(0, len(l), chunk_size):
       yield l[i:i + chunk_size]


def sorted_dict(dictionary):
    sorted_dictionary = {}
    for i in sorted(dictionary):
        sorted_dictionary[i]=dictionary[i]

    return sorted_dictionary




if __name__ == '__main__':
    random_chores(7)

